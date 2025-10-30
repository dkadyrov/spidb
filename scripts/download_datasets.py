"""
SPIDB Installer - Terminal Style

This interactive installer downloads the Stored Product Insect Dataset (SPID)
datasets from Kaggle to a local data folder and optionally builds the database.

Available datasets:
    - A-SPID: Acoustic SPID
    - M-SPID: Microwave SPID

Requirements:
    - kaggle package (pip install kaggle)
    - Kaggle API credentials configured (~/.kaggle/kaggle.json)
    - spidb package (for database building)

Usage:
    python download_datasets.py
"""

import argparse
import subprocess
import sys
from pathlib import Path

# Import database building functions
try:
    from build_database import populate_db, generate_records, generate_samples  # noqa: F401
    import spidb  # noqa: F401

    HAS_SPIDB = True
except ImportError:
    HAS_SPIDB = False


# Dataset configurations
DATASETS = {
    "aspids": {
        "name": "A-SPID (Acoustic Stored Product Insect Dataset)",
        "dataset_id": "dkadyrov/stored-product-insect-database-spidb-aspids",
        "url": "https://www.kaggle.com/datasets/dkadyrov/stored-product-insect-database-spidb-aspids",
    },
    "mspids": {
        "name": "M-SPID (Microwave Stored Product Insect Dataset)",
        "dataset_id": "dkadyrov/stored-product-insect-database-spidb-mspids",
        "url": "https://www.kaggle.com/datasets/dkadyrov/stored-product-insect-database-spidb-mspids",
    },
}


def print_header():
    """Print installer header."""
    print("\n" + "=" * 70)
    print(" " * 15 + "SPIDB Dataset Installer")
    print("=" * 70)
    print("\nStored Product Insect Database (SPIDB)")
    print("Available datasets:")
    for key, info in DATASETS.items():
        print(f"  • {info['name']}")
    print("=" * 70 + "\n")


def print_step(step_num, total_steps, message):
    """Print step progress."""
    print(f"\n[{step_num}/{total_steps}] {message}")
    print("-" * 70)


def yes_no_prompt(message, default=True):
    """Prompt user with yes/no question.

    Args:
        message: The question to ask
        default: Default answer (True for yes, False for no)

    Returns:
        bool: True for yes, False for no
    """
    suffix = " (Y/n): " if default else " (y/N): "
    while True:
        response = input(message + suffix).strip().lower()
        if not response:
            return default
        if response in ["y", "yes"]:
            return True
        elif response in ["n", "no"]:
            return False
        else:
            print("Please enter 'y' or 'n'")


def select_datasets():
    """Let user select which datasets to download."""
    print_step(1, 6, "Select datasets to download")

    print("\nAvailable datasets:")
    print("  1. ASPIDS (Acoustic SPIDB)")
    print("  2. M-SPIDS (Microwave SPIDB)")
    print("  3. Both datasets")

    while True:
        choice = input("\nEnter your choice (1/2/3): ").strip()

        if choice == "1":
            print("✓ Selected: ASPIDS")
            return ["aspids"]
        elif choice == "2":
            print("✓ Selected: M-SPIDS")
            return ["mspids"]
        elif choice == "3":
            print("✓ Selected: Both datasets")
            return ["aspids", "mspids"]
        else:
            print("✗ Invalid choice. Please enter 1, 2, or 3.")


def check_kaggle_package():
    """Check if kaggle package is installed."""
    print_step(2, 6, "Checking for Kaggle package...")
    try:
        import kaggle  # noqa: F401

        print("✓ Kaggle package found")
        return True
    except ImportError:
        print("✗ Kaggle package not found")
        return False


def install_kaggle_package():
    """Install kaggle package."""
    print("\nInstalling kaggle package...")
    response = input("Do you want to install it now? (y/n): ").lower().strip()

    if response == "y":
        try:
            print("\nInstalling...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", "kaggle"])
            print("✓ Kaggle package installed successfully")
            return True
        except subprocess.CalledProcessError:
            print("✗ Failed to install kaggle package")
            print("Please install manually: pip install kaggle")
            return False
    else:
        print("Installation cancelled. Please install manually: pip install kaggle")
        return False


def check_kaggle_credentials():
    """Check if Kaggle credentials are configured."""
    print_step(3, 6, "Checking Kaggle API credentials...")

    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"

    if kaggle_json.exists():
        print(f"✓ Credentials found at: {kaggle_json}")
        return True
    else:
        print(f"✗ Credentials not found at: {kaggle_json}")
        print("\nTo set up Kaggle credentials:")
        print("1. Go to https://www.kaggle.com/settings/account")
        print("2. Scroll to 'API' section")
        print("3. Click 'Create New Token'")
        print("4. Save kaggle.json to the path above")
        return False


def get_download_directory(step_num=4, total_steps=6):
    """Get download directory from user."""
    print_step(step_num, total_steps, "Setting up download directory...")

    default_dir = "data"
    response = input(f"Enter download directory (default: {default_dir}): ").strip()

    if not response:
        response = default_dir

    data_path = Path(response)
    data_path.mkdir(parents=True, exist_ok=True)

    print(f"✓ Download directory: {data_path.absolute()}")
    return data_path


def download_dataset(data_path, dataset_keys, step_num=5, total_steps=6):
    """Download the selected datasets."""
    print_step(step_num, total_steps, f"Downloading {len(dataset_keys)} dataset(s)...")

    import kaggle

    all_success = True
    dataset_paths = {}

    for idx, key in enumerate(dataset_keys, 1):
        dataset_info = DATASETS[key]
        dataset_id = dataset_info["dataset_id"]
        dataset_name = dataset_info["name"]

        # Create subdirectory for each dataset in the data folder
        dataset_path = data_path / key
        dataset_path.mkdir(parents=True, exist_ok=True)

        if len(dataset_keys) > 1:
            print(f"\n--- Dataset {idx}/{len(dataset_keys)}: {dataset_name} ---")

        print(f"Dataset ID: {dataset_id}")
        print(f"Destination: {dataset_path.absolute()}")
        print("This may take a few minutes depending on your connection speed...")
        print("Starting download...\n")

        try:
            kaggle.api.dataset_download_files(
                dataset_id, path=str(dataset_path), unzip=True, quiet=False
            )
            print(f"✓ {dataset_name} downloaded successfully")
            dataset_paths[key] = dataset_path
        except Exception as e:
            print(f"\n✗ Download failed for {dataset_name}: {e}")
            print("\nPossible issues:")
            print("1. You haven't accepted the dataset terms on Kaggle")
            print(f"   Visit: {dataset_info['url']}")
            print("2. Your API credentials are invalid")
            print("3. Network connectivity issues")
            all_success = False

    return all_success, dataset_paths


def get_database_options():
    """Get database building options from user.

    Returns:
        dict: Dictionary with database configuration options
    """
    print("\n" + "=" * 70)
    print("Database Building Options")
    print("=" * 70)

    if not HAS_SPIDB:
        print("\n✗ SPIDB package not available. Cannot build database.")
        print("Install with: pip install -e .")
        return None

    build_db = yes_no_prompt("\nDo you want to build the database?", default=True)

    if not build_db:
        return None

    options = {}

    # Database name
    default_db_name = "spi.db"
    db_name = input(f"\nDatabase name (default: {default_db_name}): ").strip()
    options["db_name"] = db_name if db_name else default_db_name

    # Generate records
    options["generate_records"] = yes_no_prompt(
        "Do you want to generate records?", default=True
    )

    if options["generate_records"]:
        # Generate samples
        options["generate_samples"] = yes_no_prompt(
            "Do you want to generate samples?", default=True
        )

        # Record duration
        default_duration = 60
        duration_input = input(
            f"Record duration in seconds (default: {default_duration}): "
        ).strip()

        if duration_input:
            try:
                options["duration"] = int(duration_input)
            except ValueError:
                print(f"Invalid input. Using default: {default_duration}")
                options["duration"] = default_duration
        else:
            options["duration"] = default_duration
    else:
        options["generate_samples"] = False
        options["duration"] = 60

    print("\n✓ Database options configured")
    print(f"  Database: {options['db_name']}")
    print(f"  Generate records: {options['generate_records']}")
    if options["generate_records"]:
        print(f"  Generate samples: {options['generate_samples']}")
        print(f"  Duration: {options['duration']} seconds")

    return options


def build_database(data_path, dataset_paths, db_options):
    """Build the database from downloaded datasets.

    Args:
        data_path: Base data directory path
        dataset_paths: Dictionary mapping dataset keys to their paths
        db_options: Database configuration options
    """
    print_step(7, 8, "Building Database")

    db_path = data_path / db_options["db_name"]
    print(f"Database location: {db_path.absolute()}\n")

    try:
        # Create database
        db = spidb.Database(str(db_path))
        print("✓ Database created")

        # Populate database for each dataset
        for key, dataset_path in dataset_paths.items():
            dataset_name = DATASETS[key]["name"]
            print(f"\nPopulating {dataset_name}...")

            # Look for metadata.json in the dataset directory
            metadata_file = dataset_path / "metadata.json"

            if not metadata_file.exists():
                print(f"✗ Warning: metadata.json not found in {dataset_path}")
                print(f"  Skipping {dataset_name}")
                continue

            # Get the audio files directory (usually in a subdirectory)
            # For ASPIDS, files are typically in YYYY/MM_DD structure
            file_directory = str(dataset_path)

            print(f"  Metadata: {metadata_file}")
            print(f"  Audio files: {file_directory}")

            # Populate the database
            populate_db(db=db, file_directory=file_directory, deck=str(metadata_file))
            print(f"✓ {dataset_name} populated")

        # Generate records if requested
        if db_options["generate_records"]:
            print(f"\nGenerating records (duration: {db_options['duration']}s)...")
            generate_records(db, duration=db_options["duration"], overwrite=True)
            print("✓ Records generated")

            # Generate samples if requested
            if db_options["generate_samples"]:
                print("\nGenerating samples...")
                generate_samples(db, overwrite=True)
                print("✓ Samples generated")

        print(f"\n✓ Database built successfully: {db_path.absolute()}")
        return True

    except Exception as e:
        print(f"\n✗ Database building failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def show_summary(data_path, success, dataset_keys, db_built=False, db_name=None):
    """Show installation summary."""
    step_num = 8 if db_built or db_name else 6
    total_steps = 8 if db_built or db_name else 6

    print_step(step_num, total_steps, "Installation Summary")

    if success:
        print("✓ Dataset(s) successfully downloaded!")
        print(f"\nBase location: {data_path.absolute()}")

        # Show stats for each dataset
        for key in dataset_keys:
            dataset_path = data_path / key
            dataset_name = DATASETS[key]["name"]

            print(f"\n{dataset_name}:")
            print(f"  Location: {dataset_path}")

            # Count files
            files = [f for f in dataset_path.rglob("*") if f.is_file()]

            if files:
                print(f"  Files: {len(files)}")

                # Show first few files
                for file in sorted(files)[:5]:
                    print(f"    • {file.relative_to(dataset_path)}")

                if len(files) > 5:
                    print(f"    ... and {len(files) - 5} more files")

        # Show database info if built
        if db_built and db_name:
            db_path = data_path / db_name
            if db_path.exists():
                size_mb = db_path.stat().st_size / (1024 * 1024)
                print("\nDatabase:")
                print(f"  Location: {db_path}")
                print(f"  Size: {size_mb:.2f} MB")

        print("\n" + "=" * 70)
        print(" " * 20 + "Installation Complete!")
        print("=" * 70 + "\n")
    else:
        print("✗ Installation failed or partially completed")
        print("\nPlease check the error messages above and try again.")
        print("=" * 70 + "\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="SPIDB Dataset Installer", add_help=True
    )
    parser.add_argument(
        "--non-interactive",
        action="store_true",
        help="Run in non-interactive mode with default settings",
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default="data",
        help="Directory to download the dataset to (default: data)",
    )
    parser.add_argument(
        "--datasets",
        type=str,
        choices=["aspids", "mspids", "both"],
        default="both",
        help="Which dataset(s) to download: aspids, mspids, or both (default: both)",
    )
    parser.add_argument(
        "--build-db",
        action="store_true",
        help="Build the database after downloading (non-interactive mode)",
    )
    parser.add_argument(
        "--db-name",
        type=str,
        default="spi.db",
        help="Database name (default: spi.db)",
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=60,
        help="Record duration in seconds (default: 60)",
    )
    parser.add_argument(
        "--no-records",
        action="store_true",
        help="Do not generate records (non-interactive mode)",
    )
    parser.add_argument(
        "--no-samples",
        action="store_true",
        help="Do not generate samples (non-interactive mode)",
    )

    args = parser.parse_args()

    # Print header
    print_header()

    if args.non_interactive:
        # Non-interactive mode
        print("Running in non-interactive mode...")

        # Determine which datasets to download
        if args.datasets == "both":
            dataset_keys = ["aspids", "mspids"]
        else:
            dataset_keys = [args.datasets]

        print(
            f"Datasets to download: {', '.join([DATASETS[k]['name'] for k in dataset_keys])}"
        )

        # Check/install kaggle
        if not check_kaggle_package():
            print("✗ Kaggle package required. Install with: pip install kaggle")
            sys.exit(1)

        # Check credentials
        if not check_kaggle_credentials():
            print("✗ Kaggle credentials required")
            sys.exit(1)

        # Download
        data_path = Path(args.data_dir)
        data_path.mkdir(parents=True, exist_ok=True)

        print_step(4, 6, f"Using directory: {data_path.absolute()}")
        success, dataset_paths = download_dataset(
            data_path, dataset_keys, step_num=5, total_steps=8 if args.build_db else 6
        )

        # Build database if requested
        db_built = False
        if args.build_db and success and HAS_SPIDB:
            db_options = {
                "db_name": args.db_name,
                "generate_records": not args.no_records,
                "generate_samples": not args.no_samples,
                "duration": args.duration,
            }
            db_built = build_database(data_path, dataset_paths, db_options)
        elif args.build_db and not HAS_SPIDB:
            print("\n✗ SPIDB package not available. Cannot build database.")

        show_summary(
            data_path,
            success,
            dataset_keys,
            db_built=db_built,
            db_name=args.db_name if db_built else None,
        )

        sys.exit(0 if success else 1)

    # Interactive mode
    # Step 1: Select datasets
    dataset_keys = select_datasets()

    # Step 2: Check for kaggle package
    has_kaggle = check_kaggle_package()

    if not has_kaggle:
        has_kaggle = install_kaggle_package()
        if not has_kaggle:
            print("\n✗ Cannot proceed without kaggle package")
            sys.exit(1)

    # Step 3: Check for credentials
    has_credentials = check_kaggle_credentials()

    if not has_credentials:
        print("\nPlease set up your Kaggle credentials and run the installer again.")
        sys.exit(1)

    # Step 4: Get download directory
    data_path = get_download_directory(step_num=4, total_steps=6)

    # Step 5: Download dataset(s)
    success, dataset_paths = download_dataset(
        data_path, dataset_keys, step_num=5, total_steps=6
    )

    # Step 6: Get database options
    db_options = None
    db_built = False
    if success:
        db_options = get_database_options()

        # Build database if user opted in
        if db_options:
            db_built = build_database(data_path, dataset_paths, db_options)

    # Final step: Show summary
    show_summary(
        data_path,
        success,
        dataset_keys,
        db_built=db_built,
        db_name=db_options["db_name"] if db_options else None,
    )

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
