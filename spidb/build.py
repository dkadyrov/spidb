# %%
import glob
import json
from datetime import timedelta

import pandas as pd
from sonicdb import models, utilities

from spidb import spidb


def extract_metadata(deck: str) -> tuple:
    """Extract metadata from a JSON deck file.

    Args:
        deck: Path to the JSON metadata file containing sensor, channel, subject,
            material, and event information.

    Returns:
        tuple: A tuple containing:
            - sensor (dict): Sensor configuration and specifications.
            - channels (list): List of channel configurations.
            - subjects (list): List of subject metadata dictionaries.
            - materials (list): List of material metadata dictionaries.
            - events (pd.DataFrame): DataFrame containing event records with
                datetime-converted 'start' and 'end' columns.
    """
    data = json.load(open(deck, "r"))

    sensor = data["sensor"]
    channels = data["channels"]

    subjects = data["subjects"]
    materials = data["materials"]

    events = data["events"]
    events = pd.DataFrame(events)
    events["start"] = pd.to_datetime(events["start"])
    events["end"] = pd.to_datetime(events["end"])

    return sensor, channels, subjects, materials, events


# sensor, subjects, materials, events = extract_metadata("data/aspids/metadata.json")


def populate_db(
    db: spidb.Database,
    file_directory: str,
    deck: str = None,
    sensor: dict = None,
    subjects: list = None,
    materials: list = None,
) -> None:
    """Populate the database with sensor, subject, material, event, and file data.

    This function populates a SPIDB database with metadata and audio file information.
    It can extract metadata from a deck file or use provided dictionaries. The function
    checks for existing records before inserting new ones to avoid duplicates.

    Args:
        db: SPIDB Database instance to populate.
        file_directory: Path to directory containing WAV audio files to be indexed.
        deck: Optional path to JSON metadata file. If provided, extracts sensor,
            channels, subjects, materials, and events from this file.
        sensor: Optional dictionary containing sensor configuration. Ignored if
            deck is provided.
        subjects: Optional list of subject metadata dictionaries. Ignored if deck
            is provided.
        materials: Optional list of material metadata dictionaries. Ignored if deck
            is provided.

    Returns:
        None

    Note:
        - Automatically checks for existing records before insertion to prevent duplicates.
        - Processes WAV files recursively from file_directory.
        - Commits changes to the database after each major section (sensor, subjects,
          materials, events, files).
    """

    if deck is not None:
        sensor, channels, subjects, materials, events = extract_metadata(deck)

    # check if sensor exists
    s = (
        db.session.query(spidb.Sensor)
        .filter(spidb.Sensor.name == sensor["name"])
        .first()
    )
    if s is None:
        s = spidb.Sensor(number_of_channels=sensor["number_of_channels"])
        s.name = sensor["name"]
        s.subname = sensor["subname"]
        s.manufacturer = sensor["manufacturer"]
        s.number_of_channels = sensor["number_of_channels"]
        s.type_class = sensor["type_class"]

        for c, channel in enumerate(s.channels):
            channel.type_class = channels[c]["type_class"]

        db.session.add(s)
        db.session.commit()

    for subject in subjects:
        # check if subject exists
        s = (
            db.session.query(spidb.Subject)
            .filter(spidb.Subject.name == subject["name"])
            .first()
        )

        if s is None:
            s = spidb.Subject()
            s.name = subject["name"]
            s.scientific_name = subject["scientific_name"]
            s.common_name = subject["common_name"]
            s.life_stage = subject["life_stage"]
            s.length = subject["length"]
            s.width = subject["width"]
            s.height = subject["height"]
            s.weight = subject["weight"]
            s.volume = subject["volume"]
            s.density = subject["density"]
            db.session.add(s)
            db.session.commit()

    for material in materials:
        # check if material exists
        m = (
            db.session.query(spidb.Material)
            .filter(spidb.Material.name == material["name"])
            .first()
        )

        if m is None:
            m = spidb.Material()
            m.name = material["name"]
            m.scientific_name = material["scientific_name"]
            m.common_name = material["common_name"]
            m.density = material["density"]
            db.session.add(m)
            db.session.commit()

    evs = []
    for g, group in events.groupby(["target", "material"]):
        subject = (
            db.session.query(spidb.Subject).filter(spidb.Subject.name == g[0]).first()
        )
        if subject is None:
            subject = spidb.Subject(name=g[0])
            db.session.add(subject)
            db.session.commit()
        material = (
            db.session.query(spidb.Material).filter(spidb.Material.name == g[1]).first()
        )
        if material is None:
            material = spidb.Material(name=g[1])
            db.session.add(material)
            db.session.commit()

        for e, event in group.iterrows():
            ev = spidb.Event(
                start=event["start"],
                end=event["end"],
                subject=subject,
                material=material,
                description=event["description"],
                noise=event["noise"],
                sensor=s,
            )
            evs.append(ev)
    db.session.add_all(evs)
    db.session.commit()

    files = glob.glob(file_directory + "/**/*.wav", recursive=True)

    if len(files) > 0:
        files = utilities.metadatas(files, extended=True, stevens=True)
        flist = []
        for f, file in files.iterrows():
            ff = models.File(
                filepath=file.filepath,
                filename=file.filename,
                extension="wav",
                sample_rate=file.sample_rate,
                start=file.start,
                end=file.end,
                duration=file.duration,
                channel_number=file.channel,
                channel=s.channels[file.channel],
                sensor=s,
            )
            flist.append(ff)
        db.session.add_all(flist)
        db.session.commit()


def generate_records(db, duration: int = None, overwrite: bool = True) -> None:
    """Generate time-windowed records from events in the database.

    This function creates record entries by segmenting events into fixed-duration
    time windows. Each record represents a temporal slice of an event with the
    specified duration.

    Args:
        db: SPIDB Database instance containing events to process.
        duration: Duration in seconds for each record window. If None, uses the
            database's default record_duration attribute.
        overwrite: If True, deletes all existing records and samples before
            generating new ones. Defaults to True.

    Returns:
        None

    Note:
        - Records are created sequentially from event start to end time.
        - Only complete duration windows are created; partial windows at the end
          of events are discarded.
        - When overwrite=True, both Record and Sample tables are cleared.
    """
    if duration is None:
        duration = db.record_duration
    else:
        db.record_duration = duration

    if overwrite:
        # remove all records
        db.session.query(spidb.Record).delete()
        db.session.commit()

        # remove all samples
        db.session.query(spidb.Sample).delete()
        db.session.commit()

    events = db.session.query(spidb.Event).all()

    records = []
    for event in events:
        start = event.start
        end = start + timedelta(seconds=duration)

        while end <= event.end:
            record = spidb.Record(
                start=start,
                end=end,
                event=event,
                sensor=event.sensor,
                subject=event.subject,
                material=event.material,
                noise=event.noise,
            )
            start = end
            end = start + timedelta(seconds=duration)
            records.append(record)
    db.session.add_all(records)
    db.session.commit()


def generate_samples(db: spidb.Database, overwrite: bool = True) -> None:
    """Generate samples from records by linking them to appropriate audio files.

    This function creates sample entries for each record-channel combination,
    associating them with the corresponding audio files that contain the data
    for the specified time window.

    Args:
        db: SPIDB Database instance containing records to process.
        duration: Duration in seconds for each sample window. If None, uses the
            database's default record_duration attribute.
        overwrite: If True, deletes all existing samples before generating new
            ones. Defaults to True.

    Returns:
        None

    Note:
        - Creates one sample per channel for each record.
        - Automatically matches samples to audio files based on time overlap.
        - File matching uses sensor, channel, and temporal range filters.
        - Preserves event, subject, material, and noise metadata from records.
    """
    duration = db.record_duration

    if overwrite:
        # remove all samples
        db.session.query(spidb.Sample).delete()
        db.session.commit()

    records = db.session.query(spidb.Record).all()

    samples = []
    for record in records:
        start = record.start
        end = start + timedelta(seconds=duration)

        sensor = record.sensor

        for channel in sensor.channels:
            file = (
                db.session.query(spidb.models.File)
                .filter(spidb.models.File.sensor == sensor)
                .filter(spidb.models.File.channel == channel)
                .filter(spidb.models.File.start <= end)
                .filter(spidb.models.File.end >= start)
                .first()
            )

            s = spidb.Sample(
                event=record.event,
                record=record,
                sensor=sensor,
                channel=channel,
                subject=record.subject,
                datetime=start,
                file=file,
                material=record.material,
                noise=record.noise,
            )

            samples.append(s)
        start = end
        end = start + timedelta(seconds=duration)
    db.session.add_all(samples)
    db.session.commit()
