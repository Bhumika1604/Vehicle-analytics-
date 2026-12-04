"""DeepStream pipeline: RTSP -> nvstreammux -> PGIE(YOLO) -> nvtracker(NvDCF) -> SGIE(colour)
-> nvdsanalytics(line crossing) -> probe -> PostgreSQL (async queue).
Requires DeepStream 7.x + pyds on an NVIDIA GPU. NOT executed in the build environment."""
import os, sys, queue, threading
import gi; gi.require_version("Gst", "1.0")
from gi.repository import Gst, GLib
import pyds, psycopg2

DB = os.getenv("DATABASE_URL", "postgresql://vehicle:vehicle@localhost:5432/vehicles")
RTSP = os.getenv("RTSP_URL", "rtsp://localhost:8554/traffic")
TYPES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
COLOUR_MAP = {"black": "Black", "white": "White", "red": "Red", "blue": "Blue", "grey": "Grey", "silver": "Grey"}
q = queue.Queue()

def db_writer():
    """Background thread so the GStreamer probe never blocks on the database."""
    conn = psycopg2.connect(DB); conn.autocommit = True
    while True:
        row = q.get()
        with conn.cursor() as c:
            c.execute("INSERT INTO detections(vehicle_id,vehicle_type,color,direction,source) VALUES(%s,%s,%s,%s,'rtsp')", row)

counted = set()
def probe(pad, info, _):
    batch = pyds.gst_buffer_get_nvds_batch_meta(hash(info.get_buffer()))
    lf = batch.frame_meta_list
    while lf:
        fm = pyds.NvDsFrameMeta.cast(lf.data)
        lo = fm.obj_meta_list
        while lo:
            obj = pyds.NvDsObjectMeta.cast(lo.data)
            colour = "Other"
            lc = obj.classifier_meta_list
            while lc:
                cm = pyds.NvDsClassifierMeta.cast(lc.data); ll = cm.label_info_list
                while ll:
                    colour = COLOUR_MAP.get(pyds.NvDsLabelInfo.cast(ll.data).result_class_label.lower(), "Other")
                    ll = ll.next
                lc = lc.next
            # nvdsanalytics attaches line-crossing info per object
            lu = obj.obj_user_meta_list
            while lu:
                um = pyds.NvDsUserMeta.cast(lu.data)
                if um.base_meta.meta_type == pyds.nvds_get_user_meta_type("NVIDIA.DSANALYTICSOBJ.USER_META"):
                    a = pyds.NvDsAnalyticsObjInfo.cast(um.user_meta_data)
                    if a.lcStatus and obj.object_id not in counted and obj.class_id in TYPES:
                        counted.add(obj.object_id)   # never count the same tracker ID twice
                        q.put((int(obj.object_id), TYPES[obj.class_id], colour, "in"))
                lu = lu.next
            lo = lo.next
        lf = lf.next
    return Gst.PadProbeReturn.OK

def main():
    Gst.init(None)
    threading.Thread(target=db_writer, daemon=True).start()
    d = os.path.dirname(os.path.abspath(__file__))
    p = Gst.parse_launch(
        f"uridecodebin uri={RTSP} ! m.sink_0 nvstreammux name=m batch-size=1 width=1280 height=720 live-source=1 ! "
        f"nvinfer config-file-path={d}/pgie_yolo.txt ! "
        "nvtracker ll-lib-file=/opt/nvidia/deepstream/deepstream/lib/libnvds_nvmultiobjecttracker.so "
        f"ll-config-file={d}/tracker_config.yml tracker-width=640 tracker-height=384 ! "
        f"nvinfer config-file-path={d}/sgie_color.txt ! "
        f"nvdsanalytics config-file={d}/analytics.txt name=an ! "
        "nvvideoconvert ! nvdsosd ! nvvideoconvert ! x264enc tune=zerolatency ! rtspclientsink location=rtsp://localhost:8554/annotated")
    p.get_by_name("an").get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, probe, None)
    p.set_state(Gst.State.PLAYING)
    try: GLib.MainLoop().run()
    finally: p.set_state(Gst.State.NULL)

if __name__ == "__main__":
    main()
