package com.velvet.couplesgame.ui.reward;

import android.app.Dialog;
import android.content.Context;
import android.content.DialogInterface;
import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.Toast;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.appcompat.app.AlertDialog;
import androidx.fragment.app.DialogFragment;

import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.reward.RewardVoucher;
import com.velvet.couplesgame.databinding.DialogRewardDetailBinding;
import com.velvet.couplesgame.databinding.DialogRewardWalletBinding;
import com.velvet.couplesgame.databinding.ItemRewardVoucherBinding;

import java.util.ArrayList;
import java.util.List;

/**
 * Local reward wallet built from the shipped velvet-themed layouts.
 *
 * <p>The history dialog outlives this DialogFragment: tapping "redeemed history" dismisses
 * the wallet dialog and detaches the fragment. All nested dialogs therefore use the Activity
 * context captured up front instead of {@code requireContext()}, so clicking a history entry
 * cannot crash with "Fragment not attached to a context".
 */
public class RewardVoucherWalletDialogFragment extends DialogFragment {
    public static final String TAG = "reward_voucher_wallet";

    private DialogRewardWalletBinding binding;

    public static RewardVoucherWalletDialogFragment newInstance() {
        return new RewardVoucherWalletDialogFragment();
    }

    @NonNull
    @Override
    public Dialog onCreateDialog(@Nullable Bundle savedInstanceState) {
        Context context = requireContext();
        AppContainer app = ((CouplesGameApp) context.getApplicationContext()).getContainer();
        if (!app.consentRepository.isInitialized()) {
            return new MaterialAlertDialogBuilder(context)
                    .setTitle(R.string.reward_wallet_title)
                    .setMessage(R.string.reward_wallet_rules_loading)
                    .setPositiveButton(android.R.string.ok, null)
                    .create();
        }

        List<RewardVoucher> vouchers = app.rewardVoucherManager.getAvailable(
                app.consentFilter, app.getEffectiveMaxTier());
        List<RewardVoucher> history = new ArrayList<>();
        for (RewardVoucher voucher : app.rewardVoucherManager.getAll()) {
            if (voucher.isRedeemed()) history.add(voucher);
        }

        binding = DialogRewardWalletBinding.inflate(LayoutInflater.from(context));
        binding.tvWalletHint.setText(R.string.reward_wallet_hint);
        renderVoucherCards(context, binding.containerVoucherList, vouchers, app, false);

        boolean empty = vouchers.isEmpty();
        binding.containerWalletEmpty.setVisibility(empty ? View.VISIBLE : View.GONE);
        binding.containerVoucherList.setVisibility(empty ? View.GONE : View.VISIBLE);
        limitHeightInto(context, binding.scrollRewardWallet, vouchers.size());

        MaterialAlertDialogBuilder builder = new MaterialAlertDialogBuilder(context)
                .setTitle(R.string.reward_wallet_title)
                .setView(binding.getRoot());
        if (empty) {
            builder.setPositiveButton(android.R.string.ok, null);
        } else {
            builder.setNegativeButton(android.R.string.cancel, null);
        }
        if (!history.isEmpty()) {
            builder.setNeutralButton(R.string.reward_wallet_history, null);
        }

        AlertDialog walletDialog = builder.create();
        if (!history.isEmpty()) {
            // Take over the neutral button so opening history keeps the wallet behind it
            // instead of dismissing this fragment.
            walletDialog.setOnShowListener(d -> {
                Button historyButton = walletDialog.getButton(DialogInterface.BUTTON_NEUTRAL);
                if (historyButton != null) {
                    historyButton.setOnClickListener(v -> showHistory(context, history, app));
                }
            });
        }
        return walletDialog;
    }

    /** Reuse the wallet layout for the redeemed history list. */
    private void showHistory(Context context, List<RewardVoucher> history, AppContainer app) {
        DialogRewardWalletBinding historyBinding =
                DialogRewardWalletBinding.inflate(LayoutInflater.from(context));
        historyBinding.tvWalletHint.setText(R.string.reward_wallet_history);
        historyBinding.containerWalletEmpty.setVisibility(View.GONE);
        historyBinding.containerVoucherList.setVisibility(View.VISIBLE);
        renderCardsInto(context, historyBinding.containerVoucherList, history, app, true);
        limitHeightInto(context, historyBinding.scrollRewardWallet, history.size());

        new MaterialAlertDialogBuilder(context)
                .setTitle(R.string.reward_wallet_history)
                .setView(historyBinding.getRoot())
                .setNegativeButton(android.R.string.cancel, null)
                .show();
    }

    private void renderVoucherCards(Context context, LinearLayout list,
                                    List<RewardVoucher> vouchers, AppContainer app,
                                    boolean history) {
        renderCardsInto(context, list, vouchers, app, history);
    }

    private void renderCardsInto(Context context, LinearLayout list,
                                 List<RewardVoucher> vouchers, AppContainer app,
                                 boolean history) {
        list.removeAllViews();
        for (RewardVoucher voucher : vouchers) {
            ItemRewardVoucherBinding row = ItemRewardVoucherBinding.inflate(
                    LayoutInflater.from(context), list, false);
            row.tvVoucherTag.setText(voucher.winnerName);
            row.tvVoucherBadge.setVisibility(View.VISIBLE);
            row.tvVoucherBadge.setText("T" + Math.max(1, Math.min(4, voucher.tier)));
            row.tvVoucherTitle.setText(voucher.title);
            if (history) {
                row.tvVoucherDesc.setText(R.string.reward_wallet_redeemed);
            } else {
                row.tvVoucherDesc.setText(voucher.description);
            }
            row.getRoot().setOnClickListener(v -> {
                if (history) showHistoryDetails(context, voucher);
                else showVoucher(context, app, voucher);
            });
            list.addView(row.getRoot());
        }
    }

    /** Keep a long wallet scrollable instead of covering the whole screen. */
    private void limitHeightInto(Context context, View scroll, int voucherCount) {
        int contentHeight = dp(context, 24 + voucherCount * 104);
        int maxHeight = Math.round(context.getResources().getDisplayMetrics().heightPixels * 0.58f);
        scroll.setLayoutParams(new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, Math.min(contentHeight, maxHeight)));
    }

    private void showHistoryDetails(Context context, RewardVoucher voucher) {
        DialogRewardDetailBinding detail = DialogRewardDetailBinding.inflate(
                LayoutInflater.from(context));
        detail.tvRewardDetailTitle.setText(voucher.title);
        detail.tvRewardDetailBody.setText(context.getString(R.string.reward_wallet_detail_fmt,
                voucher.winnerName, voucher.title, voucher.description));
        detail.tvRewardDetailWarning.setVisibility(View.GONE);
        detail.cbRewardConsent.setVisibility(View.GONE);
        new MaterialAlertDialogBuilder(context)
                .setTitle(R.string.reward_wallet_history)
                .setView(detail.getRoot())
                .setPositiveButton(android.R.string.ok, null)
                .show();
    }

    private void showVoucher(Context context, AppContainer app, RewardVoucher voucher) {
        DialogRewardDetailBinding detail = DialogRewardDetailBinding.inflate(
                LayoutInflater.from(context));
        detail.tvRewardDetailTitle.setText(voucher.title);
        detail.tvRewardDetailBody.setText(context.getString(R.string.reward_wallet_detail_fmt,
                voucher.winnerName, voucher.title, voucher.description));

        boolean softLimit = app.consentFilter.hasSoftLimit(voucher.tags);
        detail.tvRewardDetailWarning.setVisibility(softLimit ? View.VISIBLE : View.GONE);
        detail.cbRewardConsent.setVisibility(View.VISIBLE);
        detail.cbRewardConsent.setChecked(false);

        AlertDialog dialog = new MaterialAlertDialogBuilder(context)
                .setTitle(R.string.reward_wallet_title)
                .setView(detail.getRoot())
                .setNegativeButton(android.R.string.cancel, null)
                .setPositiveButton(R.string.reward_wallet_redeem,
                        (buttonDialog, which) -> {
                            if (!app.consentRepository.isInitialized()
                                    || !app.consentFilter.isAllowed(voucher.tags)
                                    || voucher.tier > app.getEffectiveMaxTier()) {
                                Toast.makeText(context, R.string.reward_wallet_blocked,
                                        Toast.LENGTH_LONG).show();
                                return;
                            }
                            boolean redeemed = app.rewardVoucherManager.redeem(voucher.id);
                            Toast.makeText(context, redeemed
                                            ? R.string.reward_wallet_redeemed
                                            : R.string.reward_wallet_redeem_failed,
                                    redeemed ? Toast.LENGTH_SHORT : Toast.LENGTH_LONG).show();
                        })
                .create();
        dialog.setOnShowListener(ignored -> {
            Button redeemButton = dialog.getButton(DialogInterface.BUTTON_POSITIVE);
            if (redeemButton == null) return;
            redeemButton.setEnabled(detail.cbRewardConsent.isChecked());
            detail.cbRewardConsent.setOnCheckedChangeListener((button, checked) ->
                    redeemButton.setEnabled(checked));
        });
        dialog.show();
    }

    @Override
    public void onDismiss(@NonNull DialogInterface dialog) {
        binding = null;
        super.onDismiss(dialog);
    }

    private int dp(Context context, int value) {
        return Math.round(value * context.getResources().getDisplayMetrics().density);
    }
}
