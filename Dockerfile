# Se usa una imagen oficial y ligera de Python (versión 3.10)
FROM python:3.10-slim

# Se establece el directorio de trabajo dentro del contenedor
WORKDIR /app

# Se copian primero los requerimientos para aprovechar la caché de Docker
COPY requirements.txt .

# Se instalan las dependencias sin guardar caché para reducir el tamaño de la imagen
RUN pip install --no-cache-dir -r requirements.txt

# Se copia el resto del código fuente
COPY . .

# Se expone el puerto por defecto que pide el enunciado
EXPOSE 8080

# Comando de inicio
CMD ["python", "main.py"]