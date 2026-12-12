import sys
from pathlib import Path
from app.imports import convert

if __name__ == "__main__":
    convert(sys.argv[1], Path("data/cache"))
