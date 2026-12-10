FROM centos:7

# Install Python3 for auth callback
RUN yum install -y python3 && yum clean all

# Copy SRS
COPY srs/ /usr/local/srs/

# Copy auth callback script
COPY auth_callback.py /usr/local/srs/auth_callback.py

# Expose ports: RTMP, HTTP Server, HTTP API, WebRTC UDP
EXPOSE 1935 8080 1985 8000/udp

WORKDIR /usr/local/srs

# Start auth callback in background, then start SRS in foreground
CMD ["sh", "-c", "python3 /usr/local/srs/auth_callback.py & ./objs/srs -c conf/srs.conf"]
