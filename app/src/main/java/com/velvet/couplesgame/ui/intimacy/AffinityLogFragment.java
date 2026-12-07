package com.velvet.couplesgame.ui.intimacy;

import android.graphics.Bitmap;
import android.os.Bundle;
import android.view.Gravity;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.MediaController;
import android.widget.Toast;
import android.widget.VideoView;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import androidx.recyclerview.widget.LinearLayoutManager;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.intimacy.AffinityMedia;
import com.velvet.couplesgame.core.intimacy.AffinityPost;
import com.velvet.couplesgame.core.intimacy.IntimacyMediaStore;
import com.velvet.couplesgame.databinding.FragmentAffinityLogBinding;
import com.velvet.couplesgame.ui.common.HapticHelper;

/** A private, offline moments feed for intimate memories. */
public class AffinityLogFragment extends Fragment implements AffinityAdapter.Listener {
    public static final String RESULT_CHANGED = "private_affinity_changed";

    private FragmentAffinityLogBinding binding;
    private AppContainer container;
    private AffinityAdapter adapter;
    private final java.util.List<AffinityPost> allPosts = new java.util.ArrayList<>();
    private final java.util.List<java.time.YearMonth> months = new java.util.ArrayList<>();
    private int monthIndex;
    private int moodIndex;
    private boolean filtersBound;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup parent,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentAffinityLogBinding.inflate(inflater, parent, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        container = ((CouplesGameApp) requireActivity().getApplication()).getContainer();
        requireActivity().getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);

        adapter = new AffinityAdapter(container.ioExecutor,
                IntimacyUi.themeColor(requireContext(), R.attr.velvetAccent, 0xFF7A3B5E),
                getString(R.string.affinity_name), this);
        binding.rvAffinity.setLayoutManager(new LinearLayoutManager(requireContext()));
        binding.rvAffinity.setAdapter(adapter);

        binding.btnAddAffinity.setOnClickListener(v -> {
            HapticHelper.tick(v);
            new AffinityComposerDialogFragment()
                    .show(getChildFragmentManager(), AffinityComposerDialogFragment.TAG);
        });

        getChildFragmentManager().setFragmentResultListener(
                RESULT_CHANGED, getViewLifecycleOwner(), (key, result) -> loadPosts());
        loadPosts();
    }

    private void loadPosts() {
        if (container == null) return;
        container.intimacyRepository.loadPosts(posts -> {
            if (binding == null || !isAdded() || adapter == null) return;
            allPosts.clear();
            if (posts != null) allPosts.addAll(posts);
            rebuildFilters();
            applyFilters();
            updateStats(allPosts);
        });
    }

    private void rebuildFilters() {
        if (binding == null) return;
        java.util.LinkedHashSet<java.time.YearMonth> distinct = new java.util.LinkedHashSet<>();
        for (AffinityPost post : allPosts) {
            if (post == null) continue;
            distinct.add(java.time.YearMonth.from(java.time.Instant.ofEpochMilli(post.createdAt)
                    .atZone(java.time.ZoneId.systemDefault()).toLocalDate()));
        }
        months.clear();
        months.addAll(distinct);
        months.sort(java.util.Comparator.reverseOrder());

        java.util.List<String> labels = new java.util.ArrayList<>();
        labels.add(getString(R.string.affinity_filter_all_months));
        for (java.time.YearMonth month : months) {
            labels.add(IntimacyUi.formatMonth(requireContext(), month));
        }
        android.widget.ArrayAdapter<String> monthAdapter = new android.widget.ArrayAdapter<>(
                requireContext(), android.R.layout.simple_spinner_item, labels);
        monthAdapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        binding.spinnerFilterMonth.setAdapter(monthAdapter);
        if (monthIndex >= labels.size()) monthIndex = 0;
        binding.spinnerFilterMonth.setSelection(monthIndex, false);

        if (!filtersBound) {
            filtersBound = true;
            java.util.List<String> moodLabels = new java.util.ArrayList<>();
            moodLabels.add(getString(R.string.affinity_filter_all_moods));
            for (int mood = 1; mood <= 5; mood++) {
                moodLabels.add(IntimacyUi.moodEmoji(mood));
            }
            android.widget.ArrayAdapter<String> moodAdapter = new android.widget.ArrayAdapter<>(
                    requireContext(), android.R.layout.simple_spinner_item, moodLabels);
            moodAdapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
            binding.spinnerFilterMood.setAdapter(moodAdapter);
            binding.spinnerFilterMood.setSelection(moodIndex, false);
            binding.spinnerFilterMonth.setOnItemSelectedListener(
                    new android.widget.AdapterView.OnItemSelectedListener() {
                        @Override
                        public void onItemSelected(android.widget.AdapterView<?> parent,
                                                   View view, int position, long id) {
                            monthIndex = position;
                            applyFilters();
                        }

                        @Override
                        public void onNothingSelected(android.widget.AdapterView<?> parent) {
                        }
                    });
            binding.spinnerFilterMood.setOnItemSelectedListener(
                    new android.widget.AdapterView.OnItemSelectedListener() {
                        @Override
                        public void onItemSelected(android.widget.AdapterView<?> parent,
                                                   View view, int position, long id) {
                            moodIndex = position;
                            applyFilters();
                        }

                        @Override
                        public void onNothingSelected(android.widget.AdapterView<?> parent) {
                        }
                    });
        }
    }

    private void applyFilters() {
        if (binding == null || adapter == null) return;
        java.time.YearMonth selectedMonth = monthIndex > 0 && monthIndex <= months.size()
                ? months.get(monthIndex - 1) : null;
        java.util.List<AffinityPost> filtered = new java.util.ArrayList<>();
        for (AffinityPost post : allPosts) {
            if (post == null) continue;
            if (selectedMonth != null) {
                java.time.YearMonth month = java.time.YearMonth.from(
                        java.time.Instant.ofEpochMilli(post.createdAt)
                                .atZone(java.time.ZoneId.systemDefault()).toLocalDate());
                if (!selectedMonth.equals(month)) continue;
            }
            if (moodIndex > 0 && post.mood != moodIndex) continue;
            filtered.add(post);
        }
        adapter.submit(filtered);
        boolean empty = filtered.isEmpty();
        binding.tvEmpty.setVisibility(empty ? View.VISIBLE : View.GONE);
        binding.rvAffinity.setVisibility(empty ? View.GONE : View.VISIBLE);
    }

    /** Local-only recap: how often, this month and all time. */
    private void updateStats(java.util.List<AffinityPost> posts) {
        if (binding == null) return;
        if (posts == null || posts.isEmpty()) {
            binding.tvAffinityStats.setVisibility(View.GONE);
            return;
        }
        java.time.YearMonth current = java.time.YearMonth.now();
        int thisMonth = 0;
        for (AffinityPost post : posts) {
            if (post == null) continue;
            java.time.YearMonth month = java.time.YearMonth.from(
                    java.time.Instant.ofEpochMilli(post.createdAt)
                            .atZone(java.time.ZoneId.systemDefault()).toLocalDate());
            if (month.equals(current)) thisMonth++;
        }
        binding.tvAffinityStats.setText(getString(R.string.affinity_stats_fmt,
                thisMonth, posts.size()));
        binding.tvAffinityStats.setVisibility(View.VISIBLE);
    }

    @Override
    public void onMediaClick(AffinityPost post, AffinityMedia media) {
        if (media == null) return;
        java.io.File file = new java.io.File(media.path);
        if (media.path.isEmpty() || !file.exists() || file.length() == 0) {
            showMissingMedia(media);
            return;
        }
        if (media.isVideo()) {
            showVideo(media);
        } else {
            showImage(media);
        }
    }

    private void showMissingMedia(AffinityMedia media) {
        new MaterialAlertDialogBuilder(requireContext())
                .setMessage(R.string.affinity_media_missing)
                .setPositiveButton(R.string.affinity_media_cleanup, (dialog, which) ->
                        container.intimacyRepository.deleteMedia(media.id, media,
                                this::loadPosts))
                .setNegativeButton(R.string.cycle_cancel, null)
                .show();
    }

    @Override
    public void onEdit(AffinityPost post) {
        if (post == null) return;
        HapticHelper.tick(requireView());
        AffinityComposerDialogFragment.newEditInstance(post)
                .show(getChildFragmentManager(), AffinityComposerDialogFragment.TAG);
    }

    private void showImage(AffinityMedia media) {
        ImageView imageView = new ImageView(requireContext());
        imageView.setAdjustViewBounds(true);
        imageView.setScaleType(ImageView.ScaleType.FIT_CENTER);
        FrameLayout containerView = new FrameLayout(requireContext());
        containerView.addView(imageView, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, dp(420)));

        androidx.appcompat.app.AlertDialog dialog = new MaterialAlertDialogBuilder(requireContext())
                .setView(containerView)
                .setPositiveButton(R.string.cycle_cancel, null)
                .create();
        dialog.show();

        container.ioExecutor.execute(() -> {
            Bitmap bitmap = IntimacyMediaStore.decodeSampled(media.path, 1600);
            imageView.post(() -> {
                if (!dialog.isShowing()) return;
                if (bitmap == null) {
                    dialog.dismiss();
                    Toast.makeText(requireContext(), R.string.affinity_media_missing,
                            Toast.LENGTH_SHORT).show();
                } else {
                    imageView.setImageBitmap(bitmap);
                }
            });
        });
    }

    private void showVideo(AffinityMedia media) {
        VideoView videoView = new VideoView(requireContext());
        MediaController controller = new MediaController(requireContext());
        controller.setAnchorView(videoView);
        videoView.setMediaController(controller);
        FrameLayout containerView = new FrameLayout(requireContext());
        containerView.addView(videoView, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, dp(320), Gravity.CENTER));

        androidx.appcompat.app.AlertDialog dialog = new MaterialAlertDialogBuilder(requireContext())
                .setView(containerView)
                .setPositiveButton(R.string.cycle_cancel, null)
                .create();
        dialog.setOnDismissListener(d -> videoView.stopPlayback());
        dialog.show();
        videoView.setVideoPath(media.path);
        videoView.setOnPreparedListener(mp -> videoView.start());
    }

    @Override
    public void onDelete(AffinityPost post) {
        new MaterialAlertDialogBuilder(requireContext())
                .setMessage(R.string.affinity_delete_confirm)
                .setNegativeButton(R.string.affinity_cancel, null)
                .setPositiveButton(R.string.affinity_delete_action, (dialog, which) ->
                        container.intimacyRepository.deletePost(post, () -> {
                            if (isAdded()) {
                                Toast.makeText(requireContext(),
                                        R.string.cycle_deleted, Toast.LENGTH_SHORT).show();
                            }
                            loadPosts();
                        }))
                .show();
    }

    private int dp(int value) {
        return Math.round(getResources().getDisplayMetrics().density * value);
    }

    @Override
    public void onDestroyView() {
        if (isAdded() && container != null
                && !container.entitlementManager.isScreenShieldEnabled()
                && !container.appLockManager.isEnabled()) {
            requireActivity().getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
        }
        binding = null;
        adapter = null;
        filtersBound = false;
        super.onDestroyView();
    }
}
