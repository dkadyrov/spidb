[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.11390472.svg)](https://doi.org/10.5281/zenodo.11390472)
[![Documentation Status](https://readthedocs.org/projects/spidb/badge/?version=latest)](https://spidb.readthedocs.io/en/latest/?badge=latest)

# Stored Product Insect Database (SPIDB) 

The Stored Product Insect Database (SPIDB) is a Python package that provides tools to access, manage, and build databases from the Stored Product Insect Dataset (SPID). It includes a command-line interface for downloading datasets from Kaggle and building structured databases for analysis.

The raw datasets are available at the following links: 
- [Acoustic Stored Product Insect Dataset (A-SPID)](https://www.kaggle.com/datasets/dkadyrov/stored-product-insect-database-spidb-aspids)
- [Microwave Stored Product Insect Dataset (M-SPID)](https://www.kaggle.com/datasets/dkadyrov/stored-product-insect-database-spidb-mspids)

Requests for insect-material-environment recordings can be made to: [daniel.kadyrov@gmail.com](mailto:daniel.kadyrov@gmail.com).
Recordings will be uploaded whenever available. 

## Features

- **Command-line interface** for downloading datasets and building databases
- **Database management** with support for SQLite, MySQL, and PostgreSQL
- **Organized data structure** linking audio files with rich metadata
- **Extended models** for subjects, materials, events, records, and samples
- **Built on SONICDB** framework for acoustic data management

## Requirements 

This package depends on the [Sound Organization and Network Integration for Collection/Collaboration Database (SONICDB)](https://github.com/dkadyrov/sonicdb). The requirements will install automatically during pip installation.

Optional dependencies:
- `kaggle` - Required for downloading datasets from Kaggle

## Installation

### Quick Install

Install directly from GitHub using pip: 

```bash
pip install git+https://github.com/dkadyrov/spidb.git
```

### Install with CLI Support

To use the command-line interface for downloading datasets:

```bash
pip install "git+https://github.com/dkadyrov/spidb.git#egg=spidb[cli]"
```

Or if installing locally:

```bash
pip install ".[cli]"
```

### Development Installation

For development, clone the repository and install in editable mode:

```bash
git clone https://github.com/dkadyrov/spidb.git
cd spidb
pip install -e ".[cli]"
```

## Quick Start

### Using the Command-Line Interface

The easiest way to get started is using the CLI:

```bash
# Download both datasets and build the database
spidb download --build

# Or download datasets only
spidb download

# Download a specific dataset
spidb download --dataset aspids

# Build database from previously downloaded datasets
spidb build
```

### Using Python API

```python
from spidb import Database

# Open an existing database
db = Database("data/spi.db")

# Query the database
samples = db.session.query(db.Sample).all()
events = db.session.query(db.Event).all()
```

## Command-Line Interface

### `spidb download`

Download SPIDB datasets from Kaggle.

**Options:**
- `--dataset {aspids,mspids,both}` - Which dataset to download (default: both)
- `--output, -o DIR` - Output directory (default: data)
- `--build` - Build database after downloading
- `--db-name NAME` - Database name (default: spi.db)
- `--duration SECONDS` - Record duration in seconds (default: 60)
- `--no-records` - Skip record generation
- `--no-samples` - Skip sample generation
- `--quiet, -q` - Quiet mode

**Examples:**

```bash
# Download both datasets to default location
spidb download

# Download and build database in one step
spidb download --build

# Download only acoustic dataset with custom settings
spidb download --dataset aspids --output /path/to/data

# Build database with 30-second records
spidb download --build --duration 30
```

### `spidb build`

Build SPIDB database from previously downloaded datasets.

**Options:**
- `--data-dir DIR` - Data directory containing datasets (default: data)
- `--db-name NAME` - Database name (default: spi.db)
- `--duration SECONDS` - Record duration in seconds (default: 60)
- `--no-records` - Skip record generation
- `--no-samples` - Skip sample generation

**Examples:**

```bash
# Build database with default settings
spidb build

# Build with custom settings
spidb build --db-name my_database.db --duration 120

# Build without generating samples
spidb build --no-samples
```

## Setup Requirements

### Kaggle API Credentials

To download datasets, you need Kaggle API credentials:

1. Go to https://www.kaggle.com/settings/account
2. Scroll to the "API" section
3. Click "Create New Token"
4. Save the downloaded `kaggle.json` to `~/.kaggle/kaggle.json`

**Windows:**
```powershell
mkdir $env:USERPROFILE\.kaggle
# Move kaggle.json to %USERPROFILE%\.kaggle\
```

**Linux/Mac:**
```bash
mkdir -p ~/.kaggle
# Move kaggle.json to ~/.kaggle/
chmod 600 ~/.kaggle/kaggle.json
```

## Database Schema

SPIDB extends the SONICDB framework with custom models:

- **Subject** - Extended with insect-specific attributes (scientific name, life stage, dimensions, density)
- **Material** - Substrate materials (oatmeal, rice, wheat, corn, etc.)
- **Event** - Recording sessions with associated subjects and materials
- **Record** - Time-windowed segments of events
- **Sample** - Individual channel recordings linked to files
- **File** - Audio file metadata and locations
- **Sensor** - Recording equipment specifications
- **Channel** - Individual sensor channels

## Dataset Structure

After downloading, your directory structure will be:

```
data/
├── aspids/
│   ├── metadata.json
│   └── 2023/
│       └── MM_DD/
│           └── YYYY_MM_DD_HH_MM_SS.fff_descriptor/
│               ├── YYYY_MM_DD_HH_MM_SS.fff_descriptor_Ch0_00001.wav
│               ├── YYYY_MM_DD_HH_MM_SS.fff_descriptor_Ch1_00001.wav
│               └── ...
├── mspids/
│   ├── metadata.json
│   └── 2024/
│       └── ...
└── spi.db  # (if --build was used)
```

## Python API Examples

### Opening a Database

```python
from spidb import Database

# Open existing database
db = Database("data/spi.db")
```

### Querying Data

```python
# Get all subjects
subjects = db.session.query(db.Subject).all()

# Get events for a specific subject
cowpea_beetle = db.session.query(db.Subject).filter(
    db.Subject.scientific_name == "Callosobruchus maculatus"
).first()

events = db.session.query(db.Event).filter(
    db.Event.subject == cowpea_beetle
).all()

# Get samples from a specific material
rice_samples = db.session.query(db.Sample).join(db.Material).filter(
    db.Material.name == "rice"
).all()
```

### Building a Custom Database

```python
from spidb.build import populate_db, generate_records, generate_samples
from spidb import Database

# Create new database
db = Database("my_database.db")

# Populate from dataset
populate_db(
    db=db,
    file_directory="data/aspids",
    deck="data/aspids/metadata.json"
)

# Generate records (60-second windows)
generate_records(db, duration=60, overwrite=True)

# Generate samples
generate_samples(db, overwrite=True)
```

## Documentation

Full documentation is available at [spidb.readthedocs.io](https://spidb.readthedocs.io/).

For CLI usage details, see [CLI Usage Guide](docs/CLI_USAGE.md).

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Citation

If you use this database in your research, please cite:

```bibtex
@software{kadyrov2024spidb,
  title = {Stored Product Insect Database (SPIDB)},
  author = {Kadyrov, Daniel},
  year = {2024},
  doi = {10.5281/zenodo.11390472},
  url = {https://github.com/dkadyrov/spidb}
}
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contact

Daniel Kadyrov - [daniel.kadyrov@gmail.com](mailto:daniel.kadyrov@gmail.com)

Project Link: [https://github.com/dkadyrov/spidb](https://github.com/dkadyrov/spidb)


