
#!/usr/bin/env bash
set -e

echo "Installing AMSCEL dependencies..."
pip install -r requirements.txt

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "AMSCEL build completed successfully."
