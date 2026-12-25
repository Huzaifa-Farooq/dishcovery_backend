FROM python:3.11-slim

# Set work directory
WORKDIR /app

# # copy env file
# COPY apps/dishcovery_api/.env ./.env

# Install API dependencies and the shared core package
COPY apps/dishcovery_api/requirements.txt ./requirements.txt
COPY packages/dishcovery_core ./packages/dishcovery_core
RUN pip install --no-cache-dir -r requirements.txt \
	&& pip install --no-cache-dir ./packages/dishcovery_core

# Copy application code
COPY apps/dishcovery_api/app ./app

# Expose the App Runner port
ENV PORT=8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
