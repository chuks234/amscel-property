
#!/usr/bin/env bash
set -e

echo "Checking production security..."
python manage.py check --deploy --fail-level WARNING

echo "Applying database migrations..."
python manage.py migrate --noinput

echo "Configuring AMSCEL staff roles..."
python manage.py setup_roles

echo "AMSCEL deployment preparation completed."
