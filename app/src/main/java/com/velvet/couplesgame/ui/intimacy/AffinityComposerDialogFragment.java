package com.velvet.couplesgame.ui.intimacy;

import android.app.Dialog;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.drawable.GradientDrawable;
import android.media.MediaMetadataRetriever;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.text.TextUtils;
import android.util.Size;
import android.view.Gravity;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.PickVisualMediaRequest;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.appcompat.app.AlertDialog;
import androidx.fragment.app.DialogFragment;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.intimacy.AffinityMedia;
import com.velvet.couplesgame.core.intimacy.AffinityPost;
import com.velvet.couplesgame.databinding.DialogAffinityComposerBinding;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;

/** Composer for a private moment: mood, location, note and compressed media. */
public class AffinityComposerDialogFragment extends DialogFragment {
    public static final String TAG = "private_affinity_composer";

    private static final int MAX_MEDIA = 9;
    private static final String STATE_URIS = "selected_uris";
    private static final String ARG_POST_ID = "post_id";
    private static final String ARG_MOOD = "post_mood";
    private static final String ARG_LOCATION = "post_location";
    private static final String ARG_NOTE = "post_note";
    private static final String ARG_MEDIA_COUNT = "post_media_count";

    /** Opens the composer prefilled with an existing moment so its text can be edited. */
    public static AffinityComposerDialogFragment newEditInstance(AffinityPost post) {
        AffinityComposerDialogFragment fragment = new AffinityComposerDialogFragment();
        Bundle args = new Bundle();
        args.putLong(ARG_POST_ID, post.id);
        args.putInt(ARG_MOOD, post.mood);
        args.putString(ARG_LOCATION, post.location);
        args.putString(ARG_NOTE, post.note);
        args.putInt(ARG_MEDIA_COUNT, post.media.size());
        fragment.setArguments(args);
        return fragment;
    }

    private long editPostId() {
        return getArguments() == null ? -1L : getArguments().getLong(ARG_POST_ID, -1L);
    }

    private int existingMediaCount() {
        return getArguments() == null ? 0 : getArguments().getInt(ARG_MEDIA_COUNT, 0);
    }

    private void prefillForEdit() {
        if (editPostId() <= 0 || getArguments() == null) return;
        int mood = getArguments().getInt(ARG_MOOD, 0);
        int checkedId = 0;
        switch (mood) {
            case 1: checkedId = R.id.btn_mood_1; break;
            case 2: checkedId = R.id.btn_mood_2; break;
            case 3: checkedId = R.id.btn_mood_3; break;
            case 4: checkedId = R.id.btn_mood_4; break;
            case 5: checkedId = R.id.btn_mood_5; break;
            default: break;
        }
        if (checkedId != 0) binding.toggleMood.check(checkedId);
        binding.editLocation.setText(getArguments().getString(ARG_LOCATION, ""));
        binding.editNote.setText(getArguments().getString(ARG_NOTE, ""));
    }

    private DialogAffinityComposerBinding binding;
    private AppContainer container;
    private Context appContext;
    private final List<Uri> selectedUris = new ArrayList<>();
    private boolean saving;
    private AlertDialog dialog;

    private final ActivityResultLauncher<PickVisualMediaRequest> picker =
            registerForActivityResult(new ActivityResultContracts.PickMultipleVisualMedia(MAX_MEDIA),
                    uris -> {
                        if (uris == null || uris.isEmpty()) return;
                        int capacity = Math.max(0, MAX_MEDIA - existingMediaCount());
                        for (Uri uri : uris) {
                            if (selectedUris.size() >= capacity) break;
                            if (!selectedUris.contains(uri)) selectedUris.add(uri);
                        }
                        renderPreviews();
                    });

    @Override
    public void onCreate(@Nullable Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (savedInstanceState != null) {
            ArrayList<String> saved = savedInstanceState.getStringArrayList(STATE_URIS);
            if (saved != null) {
                for (String value : saved) selectedUris.add(Uri.parse(value));
            }
        }
    }

    @NonNull
    @Override
    public Dialog onCreateDialog(@Nullable Bundle savedInstanceState) {
        binding = DialogAffinityComposerBinding.inflate(LayoutInflater.from(requireContext()));
        binding.btnMood1.setText(IntimacyUi.moodEmoji(1));
        binding.btnMood2.setText(IntimacyUi.moodEmoji(2));
        binding.btnMood3.setText(IntimacyUi.moodEmoji(3));
        binding.btnMood4.setText(IntimacyUi.moodEmoji(4));
        binding.btnMood5.setText(IntimacyUi.moodEmoji(5));
        appContext = requireContext().getApplicationContext();
        container = ((CouplesGameApp) requireActivity().getApplication()).getContainer();
        prefillForEdit();

        binding.btnAddMedia.setOnClickListener(v -> {
            binding.btnAddMedia.clearFocus();
            picker.launch(new PickVisualMediaRequest.Builder()
                    .setMediaType(ActivityResultContracts.PickVisualMedia.ImageAndVideo.INSTANCE)
                    .build());
        });

        renderPreviews();

        dialog = new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.affinity_composer_title)
                .setView(binding.getRoot())
                .setNegativeButton(R.string.affinity_cancel, null)
                .setPositiveButton(R.string.affinity_save, null)
                .create();
        dialog.setOnShowListener(ignored ->
                dialog.getButton(AlertDialog.BUTTON_POSITIVE)
                        .setOnClickListener(v -> startSave()));
        return dialog;
    }

    private void renderPreviews() {
        if (binding == null) return;
        binding.tvMediaHint.setText(getString(R.string.affinity_media_hint, MAX_MEDIA));
        LinearLayout previews = binding.mediaPreviews;
        previews.removeAllViews();
        int size = dp(72);
        for (Uri uri : new ArrayList<>(selectedUris)) {
            FrameLayout cell = new FrameLayout(requireContext());
            LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(size, size);
            params.setMargins(0, 0, dp(8), 0);
            cell.setLayoutParams(params);

            ImageView image = new ImageView(requireContext());
            image.setLayoutParams(new FrameLayout.LayoutParams(
                    FrameLayout.LayoutParams.MATCH_PARENT,
                    FrameLayout.LayoutParams.MATCH_PARENT));
            image.setScaleType(ImageView.ScaleType.CENTER_CROP);
            cell.addView(image);

            String type = appContext.getContentResolver().getType(uri);
            if (type != null && type.startsWith("video/")) {
                TextView badge = new TextView(requireContext());
                badge.setLayoutParams(new FrameLayout.LayoutParams(
                        FrameLayout.LayoutParams.WRAP_CONTENT,
                        FrameLayout.LayoutParams.WRAP_CONTENT, Gravity.CENTER));
                badge.setText("▶");
                badge.setTextColor(0xFFFFFFFF);
                badge.setTextSize(14f);
                GradientDrawable background = new GradientDrawable();
                background.setShape(GradientDrawable.OVAL);
                background.setColor(0x66000000);
                badge.setBackground(background);
                badge.setPadding(dp(7), 0, dp(7), 0);
                cell.addView(badge);
            }

            TextView remove = new TextView(requireContext());
            FrameLayout.LayoutParams removeParams = new FrameLayout.LayoutParams(dp(20), dp(20),
                    Gravity.TOP | Gravity.END);
            remove.setLayoutParams(removeParams);
            remove.setText("×");
            remove.setGravity(Gravity.CENTER);
            remove.setTextColor(0xFFFFFFFF);
            remove.setTextSize(12f);
            GradientDrawable removeBackground = new GradientDrawable();
            removeBackground.setShape(GradientDrawable.OVAL);
            removeBackground.setColor(0x99000000);
            remove.setBackground(removeBackground);
            remove.setOnClickListener(v -> {
                selectedUris.remove(uri);
                renderPreviews();
            });
            cell.addView(remove);

            previews.addView(cell);
            loadPreview(uri, image);
        }
    }

    private void loadPreview(Uri uri, ImageView image) {
        final Context context = appContext;
        container.ioExecutor.execute(() -> {
            Bitmap bitmap = null;
            try {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    bitmap = context.getContentResolver()
                            .loadThumbnail(uri, new Size(200, 200), null);
                } else {
                    String type = context.getContentResolver().getType(uri);
                    if (type != null && type.startsWith("video/")) {
                        MediaMetadataRetriever retriever = new MediaMetadataRetriever();
                        try {
                            retriever.setDataSource(context, uri);
                            bitmap = retriever.getFrameAtTime(
                                    0, MediaMetadataRetriever.OPTION_CLOSEST_SYNC);
                        } finally {
                            retriever.release();
                        }
                    } else {
                        try (InputStream in = context.getContentResolver().openInputStream(uri)) {
                            BitmapFactory.Options options = new BitmapFactory.Options();
                            options.inSampleSize = 4;
                            bitmap = BitmapFactory.decodeStream(in, null, options);
                        }
                    }
                }
            } catch (Exception ignored) {
                // The preview is cosmetic; saving still validates the file.
            }
            if (bitmap == null) return;
            final Bitmap loaded = bitmap;
            image.post(() -> image.setImageBitmap(loaded));
        });
    }

    private void startSave() {
        if (saving || binding == null) return;
        int mood = selectedMood();
        String location = text(binding.editLocation.getText());
        String note = text(binding.editNote.getText());
        if (selectedUris.isEmpty() && mood == 0 && location.isEmpty() && note.isEmpty()) {
            Toast.makeText(requireContext(), R.string.affinity_need_content,
                    Toast.LENGTH_SHORT).show();
            return;
        }
        saving = true;
        setBusy(true);
        container.intimacyMediaStore.importMedia(new ArrayList<>(selectedUris),
                (media, failed) -> {
                    if (binding == null || !isAdded()) {
                        container.intimacyMediaStore.deleteFilesSync(media);
                        return;
                    }
                    if (media.isEmpty() && failed > 0
                            && mood == 0 && location.isEmpty() && note.isEmpty()) {
                        saving = false;
                        setBusy(false);
                        Toast.makeText(requireContext(), R.string.affinity_media_failed,
                                Toast.LENGTH_SHORT).show();
                        return;
                    }
                    if (editPostId() > 0) {
                        container.intimacyRepository.updatePost(editPostId(),
                                existingMediaCount(), mood, location, note, media, () -> {
                                    if (!isAdded()) return;
                                    if (failed > 0) {
                                        Toast.makeText(requireContext(),
                                                R.string.affinity_media_failed,
                                                Toast.LENGTH_SHORT).show();
                                    }
                                    getParentFragmentManager().setFragmentResult(
                                            AffinityLogFragment.RESULT_CHANGED, new Bundle());
                                    Toast.makeText(requireContext(), R.string.affinity_saved,
                                            Toast.LENGTH_SHORT).show();
                                    dismiss();
                                });
                        return;
                    }
                    container.intimacyRepository.insertPost(
                            System.currentTimeMillis(), mood, location, note, media, id -> {
                                if (!isAdded()) return;
                                if (failed > 0) {
                                    Toast.makeText(requireContext(),
                                            R.string.affinity_media_failed,
                                            Toast.LENGTH_SHORT).show();
                                }
                                getParentFragmentManager().setFragmentResult(
                                        AffinityLogFragment.RESULT_CHANGED, new Bundle());
                                Toast.makeText(requireContext(), R.string.affinity_saved,
                                        Toast.LENGTH_SHORT).show();
                                dismiss();
                            });
                });
    }

    private void setBusy(boolean busy) {
        if (binding == null || dialog == null) return;
        dialog.setCancelable(!busy);
        dialog.setCanceledOnTouchOutside(!busy);
        binding.progressImport.setVisibility(busy ? View.VISIBLE : View.GONE);
        binding.btnAddMedia.setEnabled(!busy);
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(!busy);
        dialog.getButton(AlertDialog.BUTTON_NEGATIVE).setEnabled(!busy);
        if (busy) {
            dialog.setTitle(R.string.affinity_media_importing);
        } else {
            dialog.setTitle(R.string.affinity_composer_title);
        }
    }

    private int selectedMood() {
        int checked = binding.toggleMood.getCheckedButtonId();
        if (checked == R.id.btn_mood_1) return 1;
        if (checked == R.id.btn_mood_2) return 2;
        if (checked == R.id.btn_mood_3) return 3;
        if (checked == R.id.btn_mood_4) return 4;
        if (checked == R.id.btn_mood_5) return 5;
        return 0;
    }

    @Override
    public void onSaveInstanceState(@NonNull Bundle outState) {
        super.onSaveInstanceState(outState);
        ArrayList<String> values = new ArrayList<>();
        for (Uri uri : selectedUris) values.add(uri.toString());
        outState.putStringArrayList(STATE_URIS, values);
    }

    private static String text(CharSequence value) {
        return value == null ? "" : value.toString().trim();
    }

    private int dp(int value) {
        return Math.round(getResources().getDisplayMetrics().density * value);
    }

    @Override
    public void onDestroyView() {
        super.onDestroyView();
        binding = null;
        dialog = null;
    }
}
