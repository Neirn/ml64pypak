from pathlib import Path
import sys
import argparse
from typing import Sequence
from ml64pypak.pakformat import Pak

def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="Extracts ModLoader64 .pak files")
    parser.add_argument("-o", "--output", help="Destination folder.", type=Path)
    parser.add_argument("-i", "--input", help="Pak file to extract.", type=Path)

    args = parser.parse_args(argv)

    if args.output is None:
        print("No output specified!")
        return 1
    
    if args.input is None:
        print("No input specified!")
        return 2

    input_path: Path = args.input
    output_path: Path = args.output

    if not input_path.is_file():
        print("Input is not a file!")
        return 3
    
    if output_path.exists() and not output_path.is_dir():
        print("Output is not a directory!")
        return 4
    
    pak = Pak(str(input_path))

    if not pak.is_valid():
        print("Input is not a valid pak!")
        return 5
    
    pak.extract_all(str(output_path))

    return 0

if __name__ == "__main__":
    sys.exit(main())
