# Use the official AWS Lambda Python 3.13 base image
FROM --platform=linux/arm64 public.ecr.aws/lambda/python:3.13

WORKDIR ${LAMBDA_TASK_ROOT}

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY main.py .

# Set the CMD to your handler
CMD ["main.handler"]
