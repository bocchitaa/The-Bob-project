package bob.phone;

import com.google.zxing.*;
import com.google.zxing.common.HybridBinarizer;
import com.google.zxing.qrcode.QRCodeReader;
import java.util.Map;

/** Finds a QR code in a grey picture. Nothing in here needs Android, so it is tested on the PC. */
public final class Qr {
    private static final Map<DecodeHintType, Object> HARD = Map.of(DecodeHintType.TRY_HARDER, true, DecodeHintType.ALSO_INVERTED, true);

    private Qr() {}

    /** The words in it, or null. `line` is how many bytes one line of the picture takes. */
    public static String read(byte[] grey, int line, int width, int height) {
        LuminanceSource picture = new PlanarYUVLuminanceSource(grey, line, height, 0, 0, width, height, false);
        try {
            return new QRCodeReader().decode(new BinaryBitmap(new HybridBinarizer(picture)), HARD).getText();
        } catch (ReaderException | RuntimeException e) {
            return null; // not in this picture, maybe in the next
        }
    }
}
