# Base image with Python 3.11
FROM python:3.11-slim


# install gl dependencies for opencv, etc.
RUN apt-get update && apt-get install -y \
    python3 \
    python3-venv \
    python3-pip \
    git \
    curl \
    xvfb \
    fontconfig \
    mesa-utils \
    libgl1 \
    libgl1-mesa-dev \
    libglu1-mesa \
    libosmesa6 \
    gnupg \
    && rm -rf /var/lib/apt/lists/*


# Install curl for Node.js setup
RUN curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y nodejs \
    # Optional: build essentials for Python packages with C extensions
    && apt-get install -y build-essential\
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# Debug
# Show versions
RUN python --version && node --version && npm --version

# Current development branch
ARG BRANCH_NAME=v3

# Clone repository and checkout "v3" working branch.
# This needs to be changed based on the branch you are working on.
WORKDIR /app
RUN git clone https://gitlab.com/openflexure/openflexure-microscope-server.git --branch ${BRANCH_NAME}

# Set working directory
WORKDIR /app/openflexure-microscope-server/webapp/src
ENV NODE_OPTIONS=--openssl-legacy-provider

RUN npm install && \
    npm run build

# Python install ofm package
WORKDIR /app/openflexure-microscope-server
RUN pip install -e .

ARG GIT_USER="docker"
ARG GIT_EMAIL="docker@openflexure.org"

# pytest
# Setting fake ids for pytest
# These can be changed with user-real IDs
RUN git config --global user.name "$GIT_USER" && \
    git config --global user.email "$GIT_EMAIL"

ARG RUN_PYTEST=false

WORKDIR /app/openflexure-microscope-server

RUN if [ "$RUN_PYTEST" = "true" ]; then \
        echo "Testing flag is true! Running extra setup..."; \
        pytest \
    else \
        echo "Testing flag is false. Skipping."; \
    fi

# run server
EXPOSE 8080
WORKDIR /app/openflexure-microscope-server/webapp

ENTRYPOINT ["npm", "run", "serve"]
