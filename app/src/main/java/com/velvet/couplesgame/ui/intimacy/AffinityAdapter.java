package com.velvet.couplesgame.ui.intimacy;

import android.graphics.Bitmap;
import android.graphics.drawable.GradientDrawable;
import android.os.Handler;
import android.os.Looper;
import android.text.TextUtils;
import android.text.format.DateUtils;
import android.view.Gravity;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.GridLayout;
import android.widget.ImageView;
import android.widget.TextView;
import androidx.annotation.NonNull;
import androidx.recyclerview.widget.RecyclerView;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.intimacy.AffinityMedia;
import com.velvet.couplesgame.core.intimacy.AffinityPost;
import com.velvet.couplesgame.core.intimacy.IntimacyMediaStore;
import com.velvet.couplesgame.databinding.ItemAffinityPostBinding;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Executor;

/** Moments-style feed adapter for locally stored affinity posts. */
public class AffinityAdapter extends RecyclerView.Adapter<AffinityAdapter.Holder> {
    public interface Listener {
        void onMediaClick(AffinityPost post, AffinityMedia media);

        void onEdit(AffinityPost post);

        void onDelete(AffinityPost post);
    }

    private final Executor ioExecutor;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final Listener listener;
    private final int accentColor;
    private final String displayName;
    private final List<AffinityPost> posts = new ArrayList<>();

    public AffinityAdapter(Executor ioExecutor, int accentColor, String displayName,
                           Listener listener) {
        this.ioExecutor = ioExecutor;
        this.accentColor = accentColor;
        this.displayName = displayName;
        this.listener = listener;
    }

    public void submit(List<AffinityPost> updated) {
        posts.clear();
        if (updated != null) posts.addAll(updated);
        notifyDataSetChanged();
    }

    @NonNull
    @Override
    public Holder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        ItemAffinityPostBinding binding = ItemAffinityPostBinding.inflate(
                LayoutInflater.from(parent.getContext()), parent, false);
        return new Holder(binding);
    }

    @Override
    public void onBindViewHolder(@NonNull Holder holder, int position) {
        AffinityPost post = posts.get(position);
        ItemAffinityPostBinding binding = holder.binding;

        GradientDrawable avatar = new GradientDrawable();
        avatar.setShape(GradientDrawable.OVAL);
        avatar.setColor(accentColor);
        binding.tvAvatar.setBackground(avatar);
        binding.tvName.setText(displayName);

        CharSequence relative = DateUtils.getRelativeTimeSpanString(
                post.createdAt, System.currentTimeMillis(), DateUtils.MINUTE_IN_MILLIS,
                DateUtils.FORMAT_ABBREV_RELATIVE);
        binding.tvTime.setText(relative);

        if (post.mood >= 1 && post.mood <= 5) {
            binding.tvMood.setText(IntimacyUi.moodEmoji(post.mood));
            binding.tvMood.setVisibility(View.VISIBLE);
        } else {
            binding.tvMood.setVisibility(View.GONE);
        }

        if (TextUtils.isEmpty(post.location)) {
            binding.tvLocation.setVisibility(View.GONE);
        } else {
            binding.tvLocation.setText("📍 " + post.location);
            binding.tvLocation.setVisibility(View.VISIBLE);
        }

        if (TextUtils.isEmpty(post.note)) {
            binding.tvNote.setVisibility(View.GONE);
        } else {
            binding.tvNote.setText(post.note);
            binding.tvNote.setVisibility(View.VISIBLE);
        }

        bindMedia(binding.mediaGrid, post);
        binding.btnEditPost.setOnClickListener(v -> listener.onEdit(post));
        binding.btnDeletePost.setOnClickListener(v -> listener.onDelete(post));
    }

    private void bindMedia(GridLayout grid, AffinityPost post) {
        grid.removeAllViews();
        if (post.media.isEmpty()) {
            grid.setVisibility(View.GONE);
            return;
        }
        grid.setVisibility(View.VISIBLE);
        int size = dp(grid, 88);
        int margin = dp(grid, 3);
        for (AffinityMedia media : post.media) {
            FrameLayout cell = new FrameLayout(grid.getContext());
            GridLayout.LayoutParams params = new GridLayout.LayoutParams();
            params.width = size;
            params.height = size;
            params.setMargins(margin, margin, margin, margin);
            cell.setLayoutParams(params);

            ImageView image = new ImageView(grid.getContext());
            image.setLayoutParams(new FrameLayout.LayoutParams(
                    FrameLayout.LayoutParams.MATCH_PARENT,
                    FrameLayout.LayoutParams.MATCH_PARENT));
            image.setScaleType(ImageView.ScaleType.CENTER_CROP);
            cell.addView(image);

            if (media.isVideo()) {
                TextView badge = new TextView(grid.getContext());
                FrameLayout.LayoutParams badgeParams = new FrameLayout.LayoutParams(
                        FrameLayout.LayoutParams.WRAP_CONTENT,
                        FrameLayout.LayoutParams.WRAP_CONTENT,
                        Gravity.CENTER);
                badge.setLayoutParams(badgeParams);
                badge.setText("▶");
                badge.setTextColor(0xFFFFFFFF);
                badge.setTextSize(16f);
                GradientDrawable badgeBackground = new GradientDrawable();
                badgeBackground.setShape(GradientDrawable.OVAL);
                badgeBackground.setColor(0x66000000);
                badge.setBackground(badgeBackground);
                int pad = dp(grid, 8);
                badge.setPadding(pad, 0, pad, 0);
                cell.addView(badge);
            }

            cell.setOnClickListener(v -> listener.onMediaClick(post, media));
            grid.addView(cell);

            loadThumb(image, media.isVideo() ? media.thumbPath : media.path);
        }
    }

    private void loadThumb(ImageView image, String path) {
        if (TextUtils.isEmpty(path)) return;
        image.setTag(path);
        ioExecutor.execute(() -> {
            Bitmap bitmap = IntimacyMediaStore.decodeSampled(path, 320);
            mainHandler.post(() -> {
                if (!path.equals(image.getTag())) return;
                if (bitmap != null) {
                    image.setAlpha(1f);
                    image.setImageBitmap(bitmap);
                } else {
                    // Corrupt or deleted file: show a visible placeholder instead of a blank cell.
                    image.setImageResource(android.R.drawable.ic_menu_report_image);
                    image.setAlpha(0.55f);
                }
            });
        });
    }

    @Override
    public int getItemCount() {
        return posts.size();
    }

    private static int dp(View view, int value) {
        return Math.round(view.getResources().getDisplayMetrics().density * value);
    }

    static final class Holder extends RecyclerView.ViewHolder {
        final ItemAffinityPostBinding binding;

        Holder(ItemAffinityPostBinding binding) {
            super(binding.getRoot());
            this.binding = binding;
        }
    }
}
