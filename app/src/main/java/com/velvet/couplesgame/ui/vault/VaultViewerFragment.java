package com.velvet.couplesgame.ui.vault;

import android.app.Dialog;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.CountDownTimer;
import android.os.Handler;
import android.os.Looper;
import android.view.GestureDetector;
import android.view.LayoutInflater;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.DialogFragment;
import androidx.media3.common.MediaItem;
import androidx.media3.exoplayer.ExoPlayer;
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.vault.VaultDataSource;
import com.velvet.couplesgame.core.vault.VaultItem;
import com.velvet.couplesgame.core.vault.VaultRepository;
import com.velvet.couplesgame.databinding.FragmentVaultViewerBinding;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Full-screen decrypted viewer. Images are decoded in memory; videos play through the
 * streaming {@link VaultDataSource} so plaintext never reaches the disk. Swiping horizontally
 * walks the same newest-first list as the album grid, so photos and videos appear in order and
 * a video starts playing as soon as it is reached. Burn-after-view items destroy themselves as
 * soon as this screen (or their page) is left.
 */
public class VaultViewerFragment extends DialogFragment {

    public static final String TAG = "vault_viewer";
    public static final String RESULT_KEY = "vault_viewer_changed";
    private static final String ARG_ITEM_ID = "itemId";

    private FragmentVaultViewerBinding binding;
    private AppContainer container;
    private VaultRepository repository;
    private ExoPlayer player;
    private CountDownTimer countDown;
    private VaultItem item;
    private final List<VaultItem> items = new ArrayList<>();
    private int index;
    private GestureDetector gestures;
    private boolean resultSent;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    public static VaultViewerFragment newInstance(long itemId) {
        VaultViewerFragment fragment = new VaultViewerFragment();
        Bundle args = new Bundle();
        args.putLong(ARG_ITEM_ID, itemId);
        fragment.setArguments(args);
        return fragment;
    }

    @Override
    public void onCreate(@Nullable Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setStyle(STYLE_NO_TITLE, android.R.style.Theme_Black_NoTitleBar_Fullscreen);
    }

    @NonNull
    @Override
    public Dialog onCreateDialog(@Nullable Bundle savedInstanceState) {
        Dialog dialog = new Dialog(requireContext(), android.R.style.Theme_Black_NoTitleBar_Fullscreen);
        Window window = dialog.getWindow();
        if (window != null) {
            window.setBackgroundDrawable(new ColorDrawable(Color.BLACK));
            window.addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        }
        return dialog;
    }

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup parent,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentVaultViewerBinding.inflate(inflater, parent, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        container = ((CouplesGameApp) requireActivity().getApplication()).getContainer();
        repository = container.vaultRepository;
        binding.tvVaultViewerClose.setOnClickListener(v -> dismissAllowingStateLoss());
        setupSwipeNavigation();

        long itemId = getArguments() == null ? -1L : getArguments().getLong(ARG_ITEM_ID, -1L);
        repository.getItem(itemId, loaded -> {
            if (binding == null) return;
            if (loaded == null) {
                showError();
                return;
            }
            loadSiblings(loaded);
        });
    }

    /** The grid and the viewer share the same album query, so swiping follows the grid order. */
    private void loadSiblings(VaultItem loaded) {
        repository.loadItems(loaded.albumId, list -> {
            if (binding == null) return;
            items.clear();
            items.addAll(list);
            index = indexOf(items, loaded.id);
            if (index < 0) {
                items.add(loaded);
                index = items.size() - 1;
            }
            showItem(items.get(index));
        });
    }

    private static int indexOf(List<VaultItem> list, long id) {
        for (int i = 0; i < list.size(); i++) {
            if (list.get(i).id == id) return i;
        }
        return -1;
    }

    private void showItem(VaultItem next) {
        releasePlayer();
        cancelCountDown();
        item = next;
        if (binding == null) return;
        binding.tvVaultViewerError.setVisibility(View.GONE);
        binding.tvVaultBurnStatus.setVisibility(View.GONE);
        binding.ivVaultImage.setVisibility(View.GONE);
        binding.ivVaultImage.setImageDrawable(null);
        binding.playerView.setVisibility(View.GONE);
        binding.pbVaultViewer.setVisibility(View.VISIBLE);
        String title = next.title == null ? "" : next.title;
        if (items.size() > 1) {
            title = title + "  ·  " + (index + 1) + "/" + items.size();
        }
        binding.tvVaultViewerTitle.setText(title);
        configureBurnUi(next);
        render(next);
    }

    private void moveBy(int delta) {
        if (item == null || items.isEmpty()) return;
        int target = index + delta;
        if (target < 0 || target >= items.size()) return;
        VaultItem leaving = item;
        if (leaving.isBurnAfterView()) {
            // A burn item is consumed as soon as the viewer moves off its page.
            items.remove(index);
            repository.deleteItems(Collections.singletonList(leaving), this::sendResult);
            if (target > index) target--;
            if (target < 0 || target >= items.size()) {
                dismissAllowingStateLoss();
                return;
            }
        }
        index = target;
        showItem(items.get(index));
    }

    private void setupSwipeNavigation() {
        gestures = new GestureDetector(requireContext(),
                new GestureDetector.SimpleOnGestureListener() {
                    @Override
                    public boolean onDown(@NonNull MotionEvent e) {
                        return true;
                    }

                    @Override
                    public boolean onFling(MotionEvent e1, MotionEvent e2,
                                           float velocityX, float velocityY) {
                        if (e1 == null || e2 == null) return false;
                        float dx = e2.getX() - e1.getX();
                        float dy = e2.getY() - e1.getY();
                        float threshold = 56f * getResources().getDisplayMetrics().density;
                        if (Math.abs(dx) > threshold && Math.abs(dx) > Math.abs(dy) * 1.5f) {
                            moveBy(dx < 0 ? 1 : -1);
                            return true;
                        }
                        return false;
                    }
                });
        View.OnTouchListener listener = (v, event) -> gestures.onTouchEvent(event);
        binding.getRoot().setOnTouchListener(listener);
        binding.ivVaultImage.setOnTouchListener(listener);
        // Feed swipes to the detector but let PlayerView handle its own taps/controls.
        binding.playerView.setOnTouchListener((v, event) -> {
            gestures.onTouchEvent(event);
            return false;
        });
    }

    @Override
    public void onStop() {
        super.onStop();
        // Never leave a decrypted full-screen preview behind when the app is backgrounded.
        if (isAdded() && !requireActivity().isChangingConfigurations()) {
            dismissAllowingStateLoss();
        }
    }

    private void render(VaultItem loaded) {
        if (loaded.isVideo()) {
            container.ioExecutor.execute(() -> {
                final javax.crypto.SecretKey key;
                try {
                    key = repository.keyFor(loaded);
                } catch (Exception e) {
                    mainHandler.post(() -> {
                        if (isCurrent(loaded)) showError();
                    });
                    return;
                }
                mainHandler.post(() -> {
                    if (isCurrent(loaded)) startPlayback(loaded, key);
                });
            });
        } else {
            repository.loadFullImage(loaded, bitmap -> {
                if (!isCurrent(loaded)) return;
                if (bitmap == null) {
                    showError();
                    return;
                }
                binding.pbVaultViewer.setVisibility(View.GONE);
                binding.ivVaultImage.setVisibility(View.VISIBLE);
                binding.ivVaultImage.setImageBitmap(bitmap);
                markViewedOnce();
            });
        }
    }

    /** Guards async image/video callbacks that may land after the user swiped away. */
    private boolean isCurrent(VaultItem loaded) {
        return binding != null && item != null && item.id == loaded.id;
    }

    private void startPlayback(VaultItem loaded, javax.crypto.SecretKey key) {
        if (!isCurrent(loaded) || !isAdded()) return;
        VaultDataSource.Factory factory = VaultDataSource.factory(loaded, key);
        player = new ExoPlayer.Builder(requireContext())
                .setMediaSourceFactory(new DefaultMediaSourceFactory(factory))
                .build();
        player.addListener(new androidx.media3.common.Player.Listener() {
            @Override
            public void onPlaybackStateChanged(int state) {
                if (!isCurrent(loaded)) return;
                if (state == androidx.media3.common.Player.STATE_READY) {
                    binding.pbVaultViewer.setVisibility(View.GONE);
                    binding.playerView.setVisibility(View.VISIBLE);
                    markViewedOnce();
                }
            }
        });
        player.addListener(new androidx.media3.common.Player.Listener() {
            @Override
            public void onPlayerError(@NonNull androidx.media3.common.PlaybackException error) {
                if (isCurrent(loaded)) showError();
            }
        });
        binding.playerView.setPlayer(player);
        player.setMediaItem(MediaItem.fromUri(Uri.parse(
                VaultDataSource.SCHEME + "://item/" + loaded.id)));
        player.prepare();
        player.play();
    }

    private void configureBurnUi(VaultItem loaded) {
        if (!loaded.isBurnAfterView()) return;
        binding.tvVaultBurnStatus.setVisibility(View.VISIBLE);
        if (loaded.burnMode == VaultItem.BURN_TIMED) {
            int seconds = Math.max(1, loaded.burnSeconds);
            binding.tvVaultBurnStatus.setText(
                    getString(R.string.vault_burn_timed_fmt, seconds));
            countDown = new CountDownTimer(seconds * 1000L, 1000L) {
                @Override
                public void onTick(long millisUntilFinished) {
                    if (binding == null) return;
                    binding.tvVaultBurnStatus.setText(getString(
                            R.string.vault_burn_timed_fmt,
                            Math.max(0, millisUntilFinished / 1000L)));
                }

                @Override
                public void onFinish() {
                    dismissAllowingStateLoss();
                }
            };
            countDown.start();
        } else {
            binding.tvVaultBurnStatus.setText(R.string.vault_burn_once_badge);
        }
    }

    private void markViewedOnce() {
        if (item == null) return;
        repository.markViewed(item.id);
    }

    private void showError() {
        if (binding == null) return;
        binding.pbVaultViewer.setVisibility(View.GONE);
        binding.tvVaultViewerError.setVisibility(View.VISIBLE);
    }

    /** Stops the video the moment its page is left; the player is rebuilt for the next clip. */
    private void releasePlayer() {
        if (player != null) {
            player.pause();
            player.release();
            player = null;
        }
        if (binding != null) {
            binding.playerView.setPlayer(null);
        }
    }

    private void cancelCountDown() {
        if (countDown != null) {
            countDown.cancel();
            countDown = null;
        }
    }

    private void sendResult() {
        if (resultSent) return;
        resultSent = true;
        getParentFragmentManager().setFragmentResult(RESULT_KEY, new Bundle());
    }

    @Override
    public void onDismiss(@NonNull android.content.DialogInterface dialog) {
        cancelCountDown();
        releasePlayer();
        VaultItem current = item;
        if (current != null && current.isBurnAfterView() && repository != null) {
            repository.deleteItems(Collections.singletonList(current), this::sendResult);
        } else {
            sendResult();
        }
        super.onDismiss(dialog);
    }

    @Override
    public void onDestroyView() {
        super.onDestroyView();
        binding = null;
    }
}
