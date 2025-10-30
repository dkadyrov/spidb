"""
SPIDB Command Line Interface

Provides elegant commands for managing SPIDB datasets and databases.

Usage:
    spidb download [OPTIONS]
    spidb build [OPTIONS]
    spidb --version
    spidb --help
"""

import argparse
import subprocess
import sys
from pathlib import Path

from . import __version__

# Check for optional dependencies
try:
    import kaggle  # noqa: F401

    HAS_KAGGLE = True
except ImportError:
    HAS_KAGGLE = False

try:
    from .build import populate_db, generate_records, generate_samples  # noqa: F401
    from . import spidb  # noqa: F401

    HAS_BUILD = True
except ImportError:
    HAS_BUILD = False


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


def print_header(title="SPIDB"):
    """Print a styled header."""
    print("\n" + "=" * 70)
    print(f"{title:^70}")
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


def check_kaggle_credentials():
    """Check if Kaggle credentials are configured.

    Returns:
        bool: True if credentials exist, False otherwise
    """
    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    return kaggle_json.exists()


def install_kaggle():
    """Install kaggle package if user agrees.

    Returns:
        bool: True if installed or already exists, False otherwise
    """
    if HAS_KAGGLE:
        return True

    print("\n⚠ Kaggle package is required to download datasets.")
    response = input("Install kaggle package? (y/n): ").lower().strip()

    if response in ["y", "yes"]:
        try:
            print("Installing kaggle...")
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "kaggle", "-q"]
            )
            print("✓ Kaggle package installed")
            return True
        except subprocess.CalledProcessError:
            print("✗ Failed to install kaggle package")
            return False
    return False


def cmd_download(args):
    """Handle the download command.

    Args:
        args: Parsed command line arguments
    """
    print_header("SPIDB Dataset Downloader")

    # Check for kaggle
    if not HAS_KAGGLE and not install_kaggle():
        print("✗ Cannot proceed without kaggle package")
        print("Install manually: pip install kaggle")
        return 1

    import kaggle

    # Check credentials
    if not check_kaggle_credentials():
        print("✗ Kaggle credentials not found")
        print("\nSetup instructions:")
        print("1. Go to https://www.kaggle.com/settings/account")
        print("2. Click 'Create New Token' under API section")
        print("3. Save kaggle.json to ~/.kaggle/")
        return 1

    # Determine datasets
    if args.dataset == "both":
        dataset_keys = ["aspids", "mspids"]
    else:
        dataset_keys = [args.dataset]

    # Setup paths
    data_path = Path(args.output)
    data_path.mkdir(parents=True, exist_ok=True)

    print(f"Download directory: {data_path.absolute()}")
    print(f"Datasets: {', '.join([DATASETS[k]['name'] for k in dataset_keys])}\n")

    # Download datasets
    dataset_paths = {}
    for idx, key in enumerate(dataset_keys, 1):
        dataset_info = DATASETS[key]
        dataset_path = data_path / key
        dataset_path.mkdir(parents=True, exist_ok=True)

        print(f"[{idx}/{len(dataset_keys)}] Downloading {dataset_info['name']}...")
        print(f"  Destination: {dataset_path.absolute()}")

        try:
            kaggle.api.dataset_download_files(
                dataset_info["dataset_id"],
                path=str(dataset_path),
                unzip=True,
                quiet=args.quiet,
            )
            print("  ✓ Downloaded successfully\n")
            dataset_paths[key] = dataset_path
        except Exception as e:
            print(f"  ✗ Download failed: {e}")
            print(f"  Visit: {dataset_info['url']}\n")
            return 1

    print("✓ All datasets downloaded successfully!")

    # Build database if requested
    if args.build and HAS_BUILD:
        print("\n" + "=" * 70)
        return build_database_from_paths(data_path, dataset_paths, args)
    elif args.build:
        print("\n⚠ Cannot build database - spidb package not properly installed")
        return 1

    return 0


def cmd_build(args):
    """Handle the build command.

    Args:
        args: Parsed command line arguments
    """
    print_header("SPIDB Database Builder")

    if not HAS_BUILD:
        print("✗ Cannot build database - spidb package not properly installed")
        return 1

    data_path = Path(args.data_dir)

    # Find datasets
    dataset_paths = {}
    for key in ["aspids", "mspids"]:
        dataset_path = data_path / key
        if dataset_path.exists():
            dataset_paths[key] = dataset_path

    if not dataset_paths:
        print(f"✗ No datasets found in {data_path.absolute()}")
        print("Run 'spidb download' first to download datasets")
        return 1

    print(
        f"Found datasets: {', '.join([DATASETS[k]['name'] for k in dataset_paths.keys()])}\n"
    )

    return build_database_from_paths(data_path, dataset_paths, args)


def build_database_from_paths(data_path, dataset_paths, args):
    """Build database from dataset paths.

    Args:
        data_path: Base data directory
        dataset_paths: Dictionary of dataset keys to paths
        args: Command line arguments

    Returns:
        int: Exit code (0 for success, 1 for failure)
    """
    from .build import populate_db, generate_records, generate_samples
    import spidb

    db_path = data_path / args.db_name
    print(f"Building database: {db_path.absolute()}")

    try:
        # Create database
        db = spidb.Database(str(db_path))
        print("✓ Database created\n")

        # Populate from each dataset
        for key, dataset_path in dataset_paths.items():
            metadata_file = dataset_path / "metadata.json"

            if not metadata_file.exists():
                print(f"⚠ Skipping {DATASETS[key]['name']} - no metadata.json")
                continue

            print(f"Populating {DATASETS[key]['name']}...")
            populate_db(
                db=db, file_directory=str(dataset_path), deck=str(metadata_file)
            )
            print("✓ Populated\n")

        # Generate records
        if not args.no_records:
            print(f"Generating records (duration: {args.duration}s)...")
            generate_records(db, duration=args.duration, overwrite=True)
            print("✓ Records generated\n")

            # Generate samples
            if not args.no_samples:
                print("Generating samples...")
                generate_samples(db, overwrite=True)
                print("✓ Samples generated\n")

        # Show database info
        size_mb = db_path.stat().st_size / (1024 * 1024)
        print("=" * 70)
        print("✓ Database built successfully!")
        print(f"  Location: {db_path.absolute()}")
        print(f"  Size: {size_mb:.2f} MB")
        print("=" * 70 + "\n")

        return 0

    except Exception as e:
        print(f"✗ Database building failed: {e}")
        import traceback

        traceback.print_exc()
        return 1


def cmd_version(args):
    """Handle the version command."""
    print(f"SPIDB version {__version__}")
    return 0


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="spidb",
        description="Stored Product Insect Database (SPIDB) - CLI Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Download command
    download_parser = subparsers.add_parser(
        "download", help="Download SPIDB datasets from Kaggle"
    )
    download_parser.add_argument(
        "--dataset",
        choices=["aspids", "mspids", "both"],
        default="both",
        help="Which dataset to download (default: both)",
    )
    download_parser.add_argument(
        "--output", "-o", default="data", help="Output directory (default: data)"
    )
    download_parser.add_argument(
        "--build", action="store_true", help="Build database after downloading"
    )
    download_parser.add_argument(
        "--db-name", default="spi.db", help="Database name (default: spi.db)"
    )
    download_parser.add_argument(
        "--duration",
        type=int,
        default=60,
        help="Record duration in seconds (default: 60)",
    )
    download_parser.add_argument(
        "--no-records", action="store_true", help="Skip record generation"
    )
    download_parser.add_argument(
        "--no-samples", action="store_true", help="Skip sample generation"
    )
    download_parser.add_argument(
        "--quiet", "-q", action="store_true", help="Quiet mode"
    )

    # Build command
    build_parser = subparsers.add_parser(
        "build", help="Build SPIDB database from downloaded datasets"
    )
    build_parser.add_argument(
        "--data-dir",
        default="data",
        help="Data directory containing datasets (default: data)",
    )
    build_parser.add_argument(
        "--db-name", default="spi.db", help="Database name (default: spi.db)"
    )
    build_parser.add_argument(
        "--duration",
        type=int,
        default=60,
        help="Record duration in seconds (default: 60)",
    )
    build_parser.add_argument(
        "--no-records", action="store_true", help="Skip record generation"
    )
    build_parser.add_argument(
        "--no-samples", action="store_true", help="Skip sample generation"
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    # Route to command handlers
    commands = {
        "download": cmd_download,
        "build": cmd_build,
    }

    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
