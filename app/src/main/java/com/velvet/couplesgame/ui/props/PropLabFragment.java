package com.velvet.couplesgame.ui.props;

import android.content.Context;
import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.Toast;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;

import com.google.android.material.button.MaterialButton;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.engine.DareTimerHelper;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.PropChallengeDto;
import com.velvet.couplesgame.databinding.FragmentPropLabBinding;
import com.velvet.couplesgame.ui.common.HapticHelper;
import com.velvet.couplesgame.ui.common.PhysicsAnimator;
import com.velvet.couplesgame.ui.common.SoftLimitPromptHelper;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Prop & Sensory Lab UI.
 *
 * <p>All 32 built-in presets are rendered with the same button style. The list is
 * collapsed to the 7 core props by default and can be expanded to show every preset.
 * Every preset has hand-written, prop-specific questions in the corpus; the generic
 * {@link CustomPropQuestionGenerator} is only a fallback for locales without them.
 */
public class PropLabFragment extends Fragment {
    private static final String PREFS_PROPS = "prop_lab_local";
    private static final String LEGACY_KEY_CUSTOM_PROPS = "custom_props";
    private static final int CORE_PROP_COUNT = 7;
    private static final int PROPS_PER_ROW = 4;

    private FragmentPropLabBinding binding;
    private AppContainer container;
    private final PropLabEngine engine = new PropLabEngine();
    private final DareTimerHelper dareTimer = new DareTimerHelper();
    private final List<PropChallengeDto> baseChallenges = new ArrayList<>();
    private final Map<String, MaterialButton> propButtons = new LinkedHashMap<>();
    private boolean actorIsPlayerA = true;
    private boolean propsExpanded = false;
    private int effectiveMaxTier = 4;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup containerView,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentPropLabBinding.inflate(inflater, containerView, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        container = ((CouplesGameApp) requireActivity().getApplication()).getContainer();
        engine.attachHistoryStore(container.promptHistory);
        dropLegacyCustomProps();

        renderPropGrid();
        binding.btnPropToggleList.setOnClickListener(v -> {
            HapticHelper.tick(v);
            propsExpanded = !propsExpanded;
            renderPropGrid();
        });

        binding.btnPropTimer.setOnClickListener(v -> {
            PropChallengeDto c = engine.getCurrentChallenge();
            if (c == null || c.durationSec <= 0) return;
            binding.tvPropTimer.setVisibility(View.VISIBLE);
            dareTimer.start(c.durationSec, new DareTimerHelper.Listener() {
                @Override
                public void onTick(int secondsRemaining) {
                    if (binding != null && isAdded()) {
                        binding.tvPropTimer.setText(getString(R.string.timer_seconds_fmt, secondsRemaining));
                    }
                }

                @Override
                public void onFinish() {
                    if (binding != null && isAdded()) {
                        HapticHelper.countdownFinished(binding.getRoot());
                        binding.tvPropTimer.setText(R.string.timer_done);
                    }
                }
            });
        });

        binding.btnPropDraw.setOnClickListener(v -> {
            HapticHelper.confirm(v);
            dareTimer.cancel();
            if (engine.getCurrentChallenge() != null) {
                engine.markCompleted();
                if (engine.getCompletedCount() % 3 == 0) {
                    container.contentRepository.recordSessionStat(
                            "PROP_LAB", engine.getCompletedCount(), engine.getCompletedCount(), 0);
                }
            }
            actorIsPlayerA = !actorIsPlayerA;
            drawNext();
        });

        effectiveMaxTier = container.getEffectiveMaxTier();
        container.contentRepository.loadExtremeModesAsync(bundle -> {
            baseChallenges.clear();
            if (bundle.propChallenges != null) baseChallenges.addAll(bundle.propChallenges);
            baseChallenges.addAll(container.modeSynthesizer.synthesizePropChallenges(
                    container.assetLoader.loadGeneratorBundle(),
                    container.consentFilter, effectiveMaxTier, 48
            ));
            if (!isAdded()) return;
            requireActivity().runOnUiThread(() -> {
                if (binding == null) return;
                reloadChallengePool();
                drawNext();
            });
        });
    }

    // ------------------------------------------------------------------
    // Prop selection (single, uniform list)
    // ------------------------------------------------------------------

    /** Remove anything saved by the retired custom-prop entry point. */
    private void dropLegacyCustomProps() {
        requireContext().getSharedPreferences(PREFS_PROPS, Context.MODE_PRIVATE)
                .edit().remove(LEGACY_KEY_CUSTOM_PROPS).apply();
    }

    /** Render core (collapsed) or all 32 presets (expanded) with one shared button style. */
    private void renderPropGrid() {
        if (binding == null) return;
        binding.containerPropGrid.removeAllViews();
        propButtons.clear();

        int count = propsExpanded ? PropCatalog.ALL_PRESETS.size() : CORE_PROP_COUNT;
        int visibleCount = Math.min(count, PropCatalog.ALL_PRESETS.size());
        for (int start = 0; start < visibleCount; start += PROPS_PER_ROW) {
            LinearLayout row = new LinearLayout(requireContext());
            row.setOrientation(LinearLayout.HORIZONTAL);
            LinearLayout.LayoutParams rowParams = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
            if (start > 0) rowParams.topMargin = dp(6);
            binding.containerPropGrid.addView(row, rowParams);

            int end = Math.min(start + PROPS_PER_ROW, visibleCount);
            for (int i = start; i < end; i++) {
                PropCatalog.Prop prop = PropCatalog.ALL_PRESETS.get(i);
                MaterialButton button = (MaterialButton) LayoutInflater.from(requireContext())
                        .inflate(R.layout.item_prop_button, row, false);
                button.setText(resolvePropLabel(prop.key));
                button.setAlpha(engine.isPropSelected(prop.key) ? 1.0f : 0.42f);
                button.setOnClickListener(v -> {
                    HapticHelper.tick(v);
                    engine.toggleProp(prop.key);
                    refreshPropButtonStates();
                    reloadChallengePool();
                });
                row.addView(button);
                propButtons.put(prop.key, button);
            }
        }

        int hidden = PropCatalog.ALL_PRESETS.size() - CORE_PROP_COUNT;
        if (propsExpanded) {
            binding.btnPropToggleList.setText(R.string.props_collapse_list);
        } else {
            binding.btnPropToggleList.setText(getString(R.string.props_expand_more, hidden));
        }
    }

    private void refreshPropButtonStates() {
        for (Map.Entry<String, MaterialButton> entry : propButtons.entrySet()) {
            entry.getValue().setAlpha(engine.isPropSelected(entry.getKey()) ? 1.0f : 0.42f);
        }
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    // ------------------------------------------------------------------
    // Challenge pool + rendering
    // ------------------------------------------------------------------

    /**
     * Prefer hand-written, prop-specific challenges from the corpus. The generic template
     * generator is only a fallback for locales that do not ship dedicated questions yet,
     * so a candle never gets the same text as a block of ice.
     */
    private void reloadChallengePool() {
        if (container == null) return;
        List<PropChallengeDto> combined = new ArrayList<>(baseChallenges);

        Set<String> withDedicatedQuestions = new HashSet<>();
        for (PropChallengeDto challenge : baseChallenges) {
            if (challenge != null && challenge.propKey != null) {
                withDedicatedQuestions.add(challenge.propKey);
            }
        }

        CustomPropQuestionGenerator generator = new CustomPropQuestionGenerator();
        Map<String, List<String>> slots = container.assetLoader.loadGeneratorBundle().slots;
        for (PropCatalog.Prop preset : PropCatalog.ALL_PRESETS) {
            if (!engine.isPropSelected(preset.key)) continue;
            if (withDedicatedQuestions.contains(preset.key)) continue;
            combined.addAll(generator.generate(
                    preset.key,
                    resolvePropLabel(preset.key),
                    slots, container.consentFilter, effectiveMaxTier));
        }

        engine.loadChallenges(combined, container.consentFilter, effectiveMaxTier);
    }

    private void drawNext() {
        PropChallengeDto c = engine.drawNextChallenge();
        if (c == null) {
            binding.tvPropMeta.setText("");
            binding.tvPropBody.setText(R.string.msg_no_eligible_cards);
            binding.tvPropSoftLimitWarning.setVisibility(View.GONE);
            binding.checkPropSoftLimitAck.setVisibility(View.GONE);
            binding.tvPropTimer.setVisibility(View.GONE);
            binding.btnPropTimer.setVisibility(View.GONE);
            Toast.makeText(requireContext(), R.string.msg_no_eligible_cards, Toast.LENGTH_SHORT).show();
            return;
        }
        String actor = container.profileManager.getPlayerName(actorIsPlayerA);
        PhysicsAnimator.flipCard3D(binding.cardPropChallenge, () -> {
            if (binding == null || !isAdded()) return;
            binding.tvPropMeta.setText(actor + "  ·  " + resolvePropLabel(c.propKey));
            binding.tvPropBody.setText(c.text);
            SoftLimitPromptHelper.bind(
                    container.consentFilter,
                    c.tags,
                    binding.tvPropSoftLimitWarning,
                    binding.checkPropSoftLimitAck,
                    binding.btnPropTimer
            );
            binding.tvPropTimer.setVisibility(View.GONE);
            if (c.durationSec > 0) {
                binding.btnPropTimer.setVisibility(View.VISIBLE);
                binding.btnPropTimer.setText(getString(R.string.btn_start_timer, c.durationSec));
            } else {
                binding.btnPropTimer.setVisibility(View.GONE);
            }
        });
    }

    /** Localized label for a preset key; falls back to the catalog's label. */
    private String resolvePropLabel(String key) {
        if (key == null) return "";
        // Legacy challenges may still carry keys saved by the retired custom-prop feature.
        String plainKey = key.startsWith("custom:") ? key.substring("custom:".length()) : key;
        PropCatalog.Prop prop = PropCatalog.find(plainKey);
        if (prop == null) return plainKey;
        if (prop.labelResName != null) {
            int resId = getResources().getIdentifier(
                    prop.labelResName, "string", requireContext().getPackageName());
            if (resId != 0) return getString(resId);
        }
        return prop.fallbackLabel;
    }

    @Override
    public void onDestroyView() {
        super.onDestroyView();
        dareTimer.cancel();
        binding = null;
    }
}
