#!/bin/sh
# Loops an MP4 into MediaMTX as rtsp://localhost:8554/traffic  (usage: ./publish.sh video.mp4)
ffmpeg -re -stream_loop -1 -i "$1" -c:v libx264 -preset veryfast -tune zerolatency -an -f rtsp rtsp://localhost:8554/traffic
