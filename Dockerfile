FROM ubuntu:22.04

# Evitar interacciones durante la instalación
ENV DEBIAN_FRONTEND=noninteractive

# Instalar dependencias base de C, Python y utilidades
RUN apt-get update && apt-get install -y \
    build-essential \
    gdb \
    git \
    lcov \
    wget \
    python3 \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt
RUN python3 -m pip install --no-cache-dir -r /tmp/requirements.txt

# Descargar y compilar el fuzzer Radamsa
RUN git clone https://gitlab.com/akihe/radamsa.git /opt/radamsa \
    && cd /opt/radamsa \
    && make \
    && make install

# Configurar el directorio de trabajo por defecto
WORKDIR /workspace
COPY . /workspace