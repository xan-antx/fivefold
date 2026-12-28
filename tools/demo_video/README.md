# The program that makes the demo video

It needs Windows, Chrome and ffmpeg. It is not needed to run Fivefold.

1. Put `kokoro-v1.0.onnx` and `voices-v1.0.bin` in this folder. They come from the releases of the free project `thewh1teagle/kokoro-onnx` on GitHub, about 340 MB. They are not saved in git.
2. `pip install kokoro-onnx==0.7.0 pillow websockets` in a separate environment, and copy `website/static/manrope.woff2` into a folder `art/`. Also make a folder `shots/`.
3. Run the website on port 8710.
4. `python speak.py` makes the voice, `python capture.py` takes the pictures of the website, `python art.py` draws subtitles and titles, and `python film.py full` makes `final.mp4`.

`script.py` holds every spoken line. The numbers are typed by hand, so check them against the website when prices change. The voice is made by a computer and works offline.
