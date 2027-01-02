package bob.phone;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.*;
import android.hardware.camera2.*;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.*;
import android.os.*;
import android.util.Size;
import android.view.*;
import android.widget.*;
import java.nio.ByteBuffer;
import java.util.*;

/** The camera, until it sees the code of Bob. Pictures are looked at and thrown away. */
public class Scan extends Activity implements TextureView.SurfaceTextureListener {
    static final String FOUND = "found", WRONG = "wrong";

    private TextureView view;
    private TextView hint;
    private HandlerThread thread;
    private Handler work;            // everything about the camera happens here
    private volatile boolean live;   // false as soon as the page is left or the code is found
    private CameraDevice camera;
    private ImageReader reader;
    private Surface screen;

    @Override
    public void onCreate(Bundle old) {
        super.onCreate(old);
        FrameLayout all = new FrameLayout(this);
        all.setBackgroundColor(Color.BLACK);
        view = new TextureView(this);
        view.setSurfaceTextureListener(this);
        all.addView(view, new FrameLayout.LayoutParams(-1, -1, Gravity.CENTER));
        int edge = Math.round(24 * getResources().getDisplayMetrics().density);
        hint = new TextView(this);
        hint.setText("Point at the code in Bob's window");
        hint.setTextColor(Color.WHITE);
        hint.setTextSize(17);
        hint.setGravity(Gravity.CENTER);
        hint.setBackgroundColor(0x99000000);
        hint.setPadding(edge, edge, edge, edge * 3);
        all.addView(hint, new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM));
        setContentView(all);
        if (!allowed() && old == null) requestPermissions(new String[] {Manifest.permission.CAMERA}, 1);
    }

    private boolean allowed() {
        return checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED;
    }

    @Override
    public void onRequestPermissionsResult(int what, String[] names, int[] answers) {
        if (!allowed()) leave(WRONG, "Bob may not use the camera. Use Paste, or allow it in the settings of your phone.");
        else start();
    }

    @Override
    protected void onResume() {
        super.onResume();
        start();
    }

    @Override
    protected void onPause() {
        super.onPause();
        stop();
    }

    private void leave(String kind, String words) {
        if (isFinishing()) return;
        setResult(RESULT_OK, new Intent().putExtra(kind, words));
        finish();
    }

    // ---- the camera ----

    private void start() {
        if (live || isFinishing() || !allowed() || !view.isAvailable()) return;
        live = true;
        thread = new HandlerThread("scan");
        thread.start();
        work = new Handler(thread.getLooper());
        SurfaceTexture on = view.getSurfaceTexture();
        work.post(() -> open(on));
    }

    private void stop() {
        if (thread == null) return;
        live = false;
        work.post(this::close);
        thread.quitSafely();
        thread = null;
    }

    private void close() {
        if (camera != null) camera.close();
        if (reader != null) reader.close();
        if (screen != null) screen.release();
        camera = null;
        reader = null;
        screen = null;
    }

    private void failed() {
        runOnUiThread(() -> leave(WRONG, "The camera did not open. Use Paste instead."));
    }

    private void open(SurfaceTexture on) {
        try {
            CameraManager all = getSystemService(CameraManager.class);
            String which = null;
            for (String id : all.getCameraIdList()) {
                Integer facing = all.getCameraCharacteristics(id).get(CameraCharacteristics.LENS_FACING);
                if (facing != null && facing == CameraCharacteristics.LENS_FACING_BACK) {
                    which = id;
                    break;
                }
            }
            if (which == null) {
                failed();
                return;
            }
            CameraCharacteristics about = all.getCameraCharacteristics(which);
            Size size = size(about.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP));
            on.setDefaultBufferSize(size.getWidth(), size.getHeight());
            runOnUiThread(() -> { // the picture keeps its shape, what is too much hangs over the edge
                View room = (View) view.getParent();
                float tall = (float) size.getWidth() / size.getHeight();
                int width = Math.max(room.getWidth(), Math.round(room.getHeight() / tall));
                view.setLayoutParams(new FrameLayout.LayoutParams(width, Math.round(width * tall), Gravity.CENTER));
            });
            screen = new Surface(on);
            reader = ImageReader.newInstance(size.getWidth(), size.getHeight(), ImageFormat.YUV_420_888, 2);
            reader.setOnImageAvailableListener(this::look, work);
            int[] focus = about.get(CameraCharacteristics.CONTROL_AF_AVAILABLE_MODES);
            boolean follows = focus != null && Arrays.stream(focus).anyMatch(f -> f == CameraMetadata.CONTROL_AF_MODE_CONTINUOUS_PICTURE);
            all.openCamera(which, new CameraDevice.StateCallback() {
                @Override
                public void onOpened(CameraDevice c) {
                    if (!live || reader == null) {
                        c.close();
                        return;
                    }
                    camera = c;
                    show(follows);
                }

                @Override
                public void onDisconnected(CameraDevice c) {
                    c.close();
                    if (live) failed();
                }

                @Override
                public void onError(CameraDevice c, int error) {
                    c.close();
                    if (live) failed();
                }
            }, work);
        } catch (CameraAccessException | RuntimeException e) {
            failed();
        }
    }

    /** Sharp enough for a code and small enough to be quick. */
    private static Size size(StreamConfigurationMap map) {
        List<Size> both = new ArrayList<>(Arrays.asList(map.getOutputSizes(ImageFormat.YUV_420_888)));
        both.retainAll(Arrays.asList(map.getOutputSizes(SurfaceTexture.class)));
        Comparator<Size> area = Comparator.comparingInt(s -> s.getWidth() * s.getHeight());
        return both.stream().filter(s -> s.getWidth() <= 1280 && s.getHeight() <= 960).max(area).orElseGet(() -> Collections.min(both, area));
    }

    private void show(boolean follows) {
        try {
            CaptureRequest.Builder wish = camera.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
            wish.addTarget(screen);
            wish.addTarget(reader.getSurface());
            if (follows) wish.set(CaptureRequest.CONTROL_AF_MODE, CameraMetadata.CONTROL_AF_MODE_CONTINUOUS_PICTURE);
            camera.createCaptureSession(List.of(screen, reader.getSurface()), new CameraCaptureSession.StateCallback() {
                @Override
                public void onConfigured(CameraCaptureSession s) {
                    if (!live || camera == null) return;
                    try {
                        s.setRepeatingRequest(wish.build(), null, work);
                    } catch (CameraAccessException | RuntimeException e) {
                        failed();
                    }
                }

                @Override
                public void onConfigureFailed(CameraCaptureSession s) {
                    if (live) failed();
                }
            }, work);
        } catch (CameraAccessException | RuntimeException e) {
            failed();
        }
    }

    private void look(ImageReader from) {
        String words;
        try (Image i = from.acquireLatestImage()) {
            if (i == null || !live) return;
            Image.Plane grey = i.getPlanes()[0];
            ByteBuffer b = grey.getBuffer();
            byte[] all = new byte[grey.getRowStride() * i.getHeight()];
            b.get(all, 0, Math.min(all.length, b.remaining()));
            words = Qr.read(all, grey.getRowStride(), i.getWidth(), i.getHeight());
        } catch (RuntimeException e) {
            return; // the camera is just closing
        }
        if (words == null) return;
        if (Link.ticket(words) == null) {
            runOnUiThread(() -> hint.setText("That is not a code of Bob. On the PC: Bob > Phone > Show a code."));
            return;
        }
        live = false;
        runOnUiThread(() -> leave(FOUND, words));
    }

    @Override
    public void onSurfaceTextureAvailable(SurfaceTexture s, int w, int h) {
        start();
    }

    @Override
    public void onSurfaceTextureSizeChanged(SurfaceTexture s, int w, int h) {}

    @Override
    public boolean onSurfaceTextureDestroyed(SurfaceTexture s) {
        stop();
        return true;
    }

    @Override
    public void onSurfaceTextureUpdated(SurfaceTexture s) {}
}
