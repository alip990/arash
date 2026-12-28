set -eu
python3 work/build.py
python3 work/render.py
touch work/cache_indexes
python3 work/build.py
python3 work/render.py
