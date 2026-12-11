FROM ubuntu:24.04

# Your additional tooling
RUN apt-get update && apt-get install -y \
        python3 \
        python3-pip \
        python3-venv \
        git \
        libcap-dev \
        && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/RPiCar

#COPY pyproject.toml .
#COPY src ./src

# Create virtual environment and install project
#RUN python3 -m venv /opt/venv \
#    && /opt/venv/bin/pip install --upgrade pip \
#    && /opt/venv/bin/pip install -e .

# Prefer the virtual environment's Python and installed commands
#ENV PATH="/opt/venv/bin:$PATH"

# Install dependencies
#RUN pip install -e .
#RUN pip install --no-cache-dir .

#COPY . .

#RUN python3 -m pip install --break-system-packages -e .

#CMD ["start"]
#CMD ["python", "-m", "rpicar"]
CMD ["python", "--version"]