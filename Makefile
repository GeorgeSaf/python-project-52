install:
	uv sync --frozen

build-css:
	uv run python manage.py tailwind build --force

collectstatic:
	uv run python manage.py collectstatic --noinput

migrate:
	uv run python manage.py migrate --noinput

setup: install build-css collectstatic migrate

dev:
	uv run python manage.py runserver

lint:
	uv run ruff check .

test:
	uv run python manage.py test

build:
	./build.sh

render-start:
	.venv/bin/gunicorn task_manager.wsgi:application --bind 0.0.0.0:$${PORT:-10000}
