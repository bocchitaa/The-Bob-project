package bob.phone;

import android.content.Context;
import android.graphics.*;
import android.view.View;

/** Bob behind his counter, with the talk button on it, as in his window on the PC. */
final class Stage extends View {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Path corners = new Path();
    private final Bitmap bob;
    private final android.graphics.drawable.Drawable mic;
    private final float dp;
    private String word = "", hint = "", under = "";
    private boolean works, busy;

    Stage(Context c) {
        super(c);
        dp = c.getResources().getDisplayMetrics().density;
        bob = BitmapFactory.decodeResource(getResources(), R.drawable.bob);
        mic = c.getDrawable(R.drawable.mic).mutate();
        setContentDescription("Talk to Bob");
        setClickable(true);
        setFocusable(true);
    }

    void show(String word, String hint, String under, boolean works, boolean busy) {
        if (word.equals(this.word) && hint.equals(this.hint) && works == this.works && busy == this.busy) return;
        this.word = word;
        this.hint = hint;
        this.under = under;
        this.works = works;
        this.busy = busy;
        invalidate();
    }

    private int colour(int id) {
        return getContext().getColor(id);
    }

    @Override
    protected void onSizeChanged(int w, int h, int oldW, int oldH) {
        corners.reset();
        corners.addRoundRect(0, 0, w, h, 20 * dp, 20 * dp, Path.Direction.CW);
    }

    @Override
    protected void onDraw(Canvas c) {
        float w = getWidth(), h = getHeight(), counter = h - 96 * dp, middle = w / 2;
        c.save();
        c.clipPath(corners);
        paint.setShader(new LinearGradient(0, 0, 0, h, colour(R.color.sky), colour(R.color.sea), Shader.TileMode.CLAMP));
        c.drawRect(0, 0, w, h, paint);
        paint.setShader(null);
        paint.setColor(0x29ffffff);
        c.drawCircle(middle, counter - 60 * dp, 130 * dp, paint);
        // As big as fits under the words, cut off at his belt. He bobs while he works.
        float tall = Math.max(60 * dp, counter - 62 * dp), wide = tall * bob.getWidth() / bob.getHeight();
        float up = busy ? (float) Math.abs(Math.sin(System.currentTimeMillis() / 200.0)) * 6 * dp : 0;
        float left = middle - wide * 0.568f, top = counter + 8 * dp - tall - up;
        paint.setColor(Color.WHITE);
        c.drawBitmap(bob, null, new RectF(left, top, left + wide, top + tall), paint);
        paint.setColor(colour(R.color.card));
        c.drawRect(0, counter, w, h, paint);
        paint.setColor(colour(R.color.counter));
        c.drawRect(0, counter, w, counter + 6 * dp, paint);
        c.restore();

        paint.setTextAlign(Paint.Align.CENTER);
        paint.setColor(Color.WHITE);
        paint.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        paint.setTextSize(22 * dp);
        c.drawText(word, middle, 30 * dp, paint);
        paint.setTypeface(Typeface.DEFAULT);
        paint.setTextSize(13 * dp);
        c.drawText(hint, middle, 50 * dp, paint);

        float y = counter + 42 * dp, r = 29 * dp;
        double beat = Math.sin(System.currentTimeMillis() / (busy ? 160.0 : 700.0));
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(2.5f * dp);
        paint.setColor(colour(R.color.light));
        c.drawCircle(middle, y, r + 5 * dp + (float) beat * (busy ? 2.5f : 1f) * dp, paint);
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(colour(works ? R.color.blue : R.color.off));
        c.drawCircle(middle, y, r, paint);
        int half = Math.round(13 * dp);
        mic.setBounds(Math.round(middle) - half, Math.round(y) - half, Math.round(middle) + half, Math.round(y) + half);
        mic.draw(c);
        paint.setColor(colour(R.color.soft));
        paint.setTextSize(12 * dp);
        c.drawText(under, middle, h - 5 * dp, paint);
        // Smooth while he works, almost nothing while he waits
        if (busy && isShown()) postInvalidateDelayed(33);
    }
}
