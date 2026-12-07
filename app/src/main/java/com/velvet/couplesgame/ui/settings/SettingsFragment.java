package com.velvet.couplesgame.ui.settings;

import android.Manifest;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.app.AppCompatDelegate;
import androidx.core.content.ContextCompat;
import androidx.core.os.LocaleListCompat;
import androidx.fragment.app.Fragment;
import androidx.recyclerview.widget.LinearLayoutManager;
import com.google.android.material.datepicker.CalendarConstraints;
import com.google.android.material.datepicker.DateValidatorPointBackward;
import com.google.android.material.datepicker.MaterialDatePicker;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.backup.AppBackupManager;
import com.velvet.couplesgame.core.backup.RestartActivity;
import com.velvet.couplesgame.core.i18n.LocaleManager;
import com.velvet.couplesgame.core.profile.TogetherDateFormat;
import com.velvet.couplesgame.data.local.entity.SessionStatEntity;
import com.velvet.couplesgame.databinding.FragmentSettingsBinding;
import com.velvet.couplesgame.ui.common.BackupPassphraseDialog;
import com.velvet.couplesgame.ui.common.HapticHelper;
import com.velvet.couplesgame.ui.onboarding.OnboardingDialogFragment;
import com.velvet.couplesgame.ui.paywall.PaywallDialogFragment;
import com.velvet.couplesgame.ui.security.AppLockDialogFragment;
import com.velvet.couplesgame.widget.AnniversaryWidgetProvider;
import java.text.DateFormat;
import java.time.LocalDate;
import java.util.Date;
import java.util.Locale;

public class SettingsFragment extends Fragment {
    private FragmentSettingsBinding binding;
    private AppContainer container;
    private AppBackupManager backupManager;
    private AlertDialog backupProgressDialog;
    private String pendingExportPassphrase;
    private boolean updatingAppLockSwitch;
    private boolean updatingDailyReminderSwitch;

    private final ActivityResultLauncher<String> backupExportLauncher =
            registerForActivityResult(new ActivityResultContracts.CreateDocument("application/zip"),
                    uri -> {
                        if (uri == null || backupManager == null) return;
                        exportBackup(uri);
                    });

    private final ActivityResultLauncher<String[]> backupImportLauncher =
            registerForActivityResult(new ActivityResultContracts.OpenDocument(),
                    uri -> {
                        if (uri == null || backupManager == null) return;
                        inspectBackup(uri);
                    });

    private final ActivityResultLauncher<String> notificationPermissionLauncher =
            registerForActivityResult(new ActivityResultContracts.RequestPermission(), granted -> {
                if (!isAdded() || container == null) return;
                if (granted) {
                    applyDailyReminder(true);
                } else {
                    applyDailyReminder(false);
                    Toast.makeText(requireContext(), R.string.daily_reminder_permission_denied,
                            Toast.LENGTH_LONG).show();
                }
            });

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup containerView,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentSettingsBinding.inflate(inflater, containerView, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        container = ((CouplesGameApp) requireActivity().getApplication()).getContainer();
        backupManager = new AppBackupManager(requireContext(), container);

        SessionStatAdapter statAdapter = new SessionStatAdapter();
        binding.rvSessionStats.setLayoutManager(new LinearLayoutManager(requireContext()) {
            @Override
            public boolean canScrollVertically() {
                return false;
            }
        });
        binding.rvSessionStats.setAdapter(statAdapter);

        container.profileManager.observeState().observe(getViewLifecycleOwner(), state -> {
            if (binding == null) return;
            binding.tvCoupleSummary.setText(getString(
                    R.string.settings_couple_summary,
                    state.partnerA.name,
                    state.partnerB.name,
                    state.safeWord
            ));
            statAdapter.setPartnerNames(state.partnerA.name, state.partnerB.name);
            updateTogetherDateUi();
        });

        binding.btnEditCoupleProfile.setOnClickListener(v -> {
            HapticHelper.tick(v);
            OnboardingDialogFragment.newInstance(false)
                    .show(getChildFragmentManager(), "edit_couple_settings");
        });

        binding.btnSetTogetherDate.setOnClickListener(v -> {
            HapticHelper.tick(v);
            openTogetherDatePicker();
        });
        binding.btnPinAnniversaryWidget.setOnClickListener(v -> {
            HapticHelper.tick(v);
            requestPinAnniversaryWidget();
        });

        updateTogetherDateUi();

        updateLanguageButtonsUi();
        binding.btnLangEn.setOnClickListener(v -> switchLanguage(LocaleManager.LANG_EN));
        binding.btnLangZh.setOnClickListener(v -> switchLanguage(LocaleManager.LANG_ZH_CN));
        binding.btnLangZhTw.setOnClickListener(v -> switchLanguage(LocaleManager.LANG_ZH_TW));
        binding.btnLangJa.setOnClickListener(v -> switchLanguage(LocaleManager.LANG_JA));
        binding.btnLangKo.setOnClickListener(v -> switchLanguage(LocaleManager.LANG_KO));
        binding.btnLangEs.setOnClickListener(v -> switchLanguage(LocaleManager.LANG_ES));
        binding.btnLangFr.setOnClickListener(v -> switchLanguage(LocaleManager.LANG_FR));
        binding.btnLangPt.setOnClickListener(v -> switchLanguage(LocaleManager.LANG_PT_BR));

        container.entitlementManager.observePremiumStatus().observe(getViewLifecycleOwner(), isVip -> {
            if (binding == null) return;
            boolean unlocked = Boolean.TRUE.equals(isVip);
            binding.tvVipStatus.setText(unlocked ? R.string.settings_vip_active : R.string.settings_vip_free);
            binding.btnUpgradeVip.setVisibility(unlocked ? View.GONE : View.VISIBLE);
        });

        binding.btnUpgradeVip.setOnClickListener(v -> {
            HapticHelper.tick(v);
            PaywallDialogFragment.newInstance(null, null).show(getChildFragmentManager(), "paywall_settings");
        });

        binding.btnRestorePurchases.setOnClickListener(v -> {
            HapticHelper.tick(v);
            container.billingBridge.startConnectionAndSync();
            Toast.makeText(requireContext(), R.string.paywall_restoring, Toast.LENGTH_SHORT).show();
        });

        binding.switchScreenShield.setChecked(container.entitlementManager.isScreenShieldEnabled());
        binding.switchScreenShield.setOnCheckedChangeListener((btn, checked) -> {
            HapticHelper.tick(btn);
            container.entitlementManager.setScreenShieldEnabled(checked);
            updatePrivacyWindowFlags();
        });

        binding.switchAppLock.setChecked(container.appLockManager.isEnabled());
        binding.switchAppLock.setOnCheckedChangeListener((btn, checked) -> {
            if (updatingAppLockSwitch) return;
            HapticHelper.tick(btn);
            if (checked && !AppLockDialogFragment.isAuthenticationAvailable(requireContext())) {
                setAppLockSwitchChecked(false);
                Toast.makeText(requireContext(), R.string.app_lock_auth_unavailable,
                        Toast.LENGTH_LONG).show();
                return;
            }
            if (!container.appLockManager.setEnabled(checked)) {
                setAppLockSwitchChecked(!checked);
                Toast.makeText(requireContext(), R.string.app_lock_state_save_failed,
                        Toast.LENGTH_LONG).show();
                return;
            }
            updatePrivacyWindowFlags();
        });

        binding.switchDailyReminder.setChecked(container.dailyReminderManager.isEnabled());
        binding.switchDailyReminder.setOnCheckedChangeListener((btn, checked) -> {
            if (updatingDailyReminderSwitch) return;
            HapticHelper.tick(btn);
            if (checked && needsNotificationPermission()) {
                notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS);
                return;
            }
            applyDailyReminder(checked);
        });

        binding.btnDisguiseIcon.setOnClickListener(v -> {
            HapticHelper.tick(v);
            showDisguiseIconPicker();
        });
        updateDisguiseIconButton();

        binding.btnPrivacyPromise.setOnClickListener(v ->
                new MaterialAlertDialogBuilder(requireContext())
                        .setTitle(R.string.settings_privacy_title)
                        .setMessage(R.string.settings_privacy_body)
                        .setPositiveButton(android.R.string.ok, null)
                        .show()
        );

        binding.btnBackupExport.setOnClickListener(v -> {
            HapticHelper.tick(v);
            BackupPassphraseDialog.show(requireContext(),
                    R.string.settings_backup_passphrase_title,
                    R.string.settings_backup_passphrase_export_msg,
                    true, null, passphrase -> {
                        pendingExportPassphrase = passphrase;
                        backupExportLauncher.launch(AppBackupManager.suggestedFileName());
                    });
        });
        binding.btnBackupImport.setOnClickListener(v -> {
            HapticHelper.tick(v);
            backupImportLauncher.launch(new String[]{
                    "application/zip", "application/x-zip-compressed", "application/octet-stream"
            });
        });

        binding.btnClearMatches.setOnClickListener(v ->
                container.contentRepository.clearBlindMatches(() -> {
                    if (!isAdded()) return;
                    requireActivity().runOnUiThread(() ->
                            Toast.makeText(requireContext(), R.string.settings_matches_cleared, Toast.LENGTH_SHORT).show()
                    );
                })
        );

        binding.btnClearHistory.setOnClickListener(v ->
                container.contentRepository.clearSessionHistory(() -> {
                    if (!isAdded()) return;
                    requireActivity().runOnUiThread(() ->
                            Toast.makeText(requireContext(), R.string.settings_history_cleared, Toast.LENGTH_SHORT).show()
                    );
                })
        );

        container.contentRepository.observeSessionStats().observe(getViewLifecycleOwner(), stats -> {
            if (binding == null) return;
            statAdapter.submitList(stats);
            int totalSessions = stats != null ? stats.size() : 0;
            int totalScore = 0;
            if (stats != null) {
                for (SessionStatEntity s : stats) {
                    totalScore += s.playerACompleted + s.playerBCompleted;
                }
            }
            binding.tvStatsSummary.setText(getString(R.string.settings_stats_summary, totalSessions, totalScore));
            binding.tvStatsEmpty.setVisibility(totalSessions == 0 ? View.VISIBLE : View.GONE);
        });
    }

    private void exportBackup(Uri targetUri) {
        String passphrase = pendingExportPassphrase;
        pendingExportPassphrase = null;
        if (passphrase == null) {
            Toast.makeText(requireContext(), R.string.settings_backup_export_failed,
                    Toast.LENGTH_LONG).show();
            return;
        }
        showBackupProgress(R.string.settings_backup_exporting);
        backupManager.exportToUri(targetUri, passphrase.toCharArray(),
                new AppBackupManager.Callback<AppBackupManager.Summary>() {
            @Override
            public void onSuccess(AppBackupManager.Summary summary) {
                hideBackupProgress();
                if (!isAdded()) return;
                Toast.makeText(requireContext(),
                        getString(R.string.settings_backup_exported, summary.files),
                        Toast.LENGTH_LONG).show();
            }

            @Override
            public void onError(Exception error) {
                hideBackupProgress();
                if (!isAdded()) return;
                Toast.makeText(requireContext(), R.string.settings_backup_export_failed,
                        Toast.LENGTH_LONG).show();
            }
        });
    }

    private void inspectBackup(Uri sourceUri) {
        showBackupProgress(R.string.settings_backup_reading);
        backupManager.prepareRestore(sourceUri, new AppBackupManager.Callback<AppBackupManager.Preview>() {
            @Override
            public void onSuccess(AppBackupManager.Preview preview) {
                hideBackupProgress();
                if (!isAdded()) {
                    backupManager.discard(preview);
                    return;
                }
                if (preview.requiresVaultPassphrase) {
                    requestVaultPassphrase(preview);
                } else {
                    showRestorePreview(preview);
                }
            }

            @Override
            public void onError(Exception error) {
                hideBackupProgress();
                if (!isAdded()) return;
                Toast.makeText(requireContext(), R.string.settings_backup_invalid,
                        Toast.LENGTH_LONG).show();
            }
        });
    }

    private void requestVaultPassphrase(AppBackupManager.Preview preview) {
        BackupPassphraseDialog.show(requireContext(),
                R.string.settings_backup_unlock_title,
                R.string.settings_backup_unlock_msg,
                false,
                () -> backupManager.discard(preview),
                passphrase -> unlockVault(preview, passphrase));
    }

    private void unlockVault(AppBackupManager.Preview preview, String passphrase) {
        showBackupProgress(R.string.settings_backup_unlocking);
        backupManager.unlockVault(preview, passphrase.toCharArray(),
                new AppBackupManager.Callback<Void>() {
                    @Override
                    public void onSuccess(Void value) {
                        hideBackupProgress();
                        showRestorePreview(preview);
                    }

                    @Override
                    public void onError(Exception error) {
                        hideBackupProgress();
                        if (!isAdded()) return;
                        Toast.makeText(requireContext(),
                                R.string.settings_backup_wrong_passphrase,
                                Toast.LENGTH_LONG).show();
                        requestVaultPassphrase(preview);
                    }
                });
    }

    private void showRestorePreview(AppBackupManager.Preview preview) {
        if (!isAdded()) {
            backupManager.discard(preview);
            return;
        }
        DateFormat format = DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.SHORT);
        String createdAt = format.format(new Date(preview.createdAt));
        String body = preview.vaultItems > 0
                ? getString(R.string.settings_backup_preview_body_vault, createdAt,
                preview.files, AppBackupManager.formatSize(preview.bytes), preview.vaultItems)
                : getString(R.string.settings_backup_preview_body, createdAt, preview.files,
                AppBackupManager.formatSize(preview.bytes));
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.settings_backup_preview_title)
                .setMessage(body)
                .setNegativeButton(R.string.action_cancel,
                        (dialog, which) -> backupManager.discard(preview))
                .setPositiveButton(R.string.settings_backup_restore_confirm,
                        (dialog, which) -> startRestore(preview))
                .setOnCancelListener(dialog -> backupManager.discard(preview))
                .show();
    }

    private void startRestore(AppBackupManager.Preview preview) {
        showBackupProgress(R.string.settings_backup_importing);
        backupManager.restore(preview, new AppBackupManager.Callback<Void>() {
            @Override
            public void onSuccess(Void value) {
                hideBackupProgress();
                showRestoreComplete();
            }

            @Override
            public void onError(Exception error) {
                hideBackupProgress();
                backupManager.discard(preview);
                if (!isAdded()) return;
                Toast.makeText(requireContext(), R.string.settings_backup_import_failed,
                        Toast.LENGTH_LONG).show();
            }
        });
    }

    private void showRestoreComplete() {
        if (!isAdded()) return;
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.settings_backup_restored_title)
                .setMessage(R.string.settings_backup_restored_body)
                .setCancelable(false)
                .setPositiveButton(R.string.settings_backup_restart,
                        (dialog, which) -> restartApp())
                .show();
    }

    private void restartApp() {
        if (!isAdded()) return;
        Context appContext = requireContext().getApplicationContext();
        Intent restart = new Intent(appContext, RestartActivity.class);
        restart.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        appContext.startActivity(restart);
        requireActivity().finishAffinity();
        android.os.Process.killProcess(android.os.Process.myPid());
    }

    private void showBackupProgress(int messageRes) {
        if (!isAdded()) return;
        hideBackupProgress();
        int padding = Math.round(24 * getResources().getDisplayMetrics().density);
        LinearLayout layout = new LinearLayout(requireContext());
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setGravity(Gravity.CENTER_HORIZONTAL);
        layout.setPadding(padding, padding, padding, padding);
        ProgressBar bar = new ProgressBar(requireContext());
        bar.setIndeterminate(true);
        layout.addView(bar);
        TextView label = new TextView(requireContext());
        label.setText(messageRes);
        label.setGravity(Gravity.CENTER);
        label.setPadding(0, padding / 2, 0, 0);
        layout.addView(label);
        backupProgressDialog = new MaterialAlertDialogBuilder(requireContext())
                .setView(layout)
                .setCancelable(false)
                .create();
        backupProgressDialog.show();
    }

    private void hideBackupProgress() {
        if (backupProgressDialog != null) {
            backupProgressDialog.dismiss();
            backupProgressDialog = null;
        }
    }

    private void setAppLockSwitchChecked(boolean checked) {
        updatingAppLockSwitch = true;
        binding.switchAppLock.setChecked(checked);
        updatingAppLockSwitch = false;
    }

    private boolean needsNotificationPermission() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) return false;
        return ContextCompat.checkSelfPermission(requireContext(),
                Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED;
    }

    private void applyDailyReminder(boolean enabled) {
        if (enabled) {
            container.dailyReminderManager.enable();
        } else {
            container.dailyReminderManager.disable();
        }
        if (binding == null) return;
        updatingDailyReminderSwitch = true;
        binding.switchDailyReminder.setChecked(enabled);
        updatingDailyReminderSwitch = false;
    }

    private static final String[] DISGUISE_IDS = {
            "default", "notes", "calendar", "weather", "photos", "music"
    };

    private CharSequence[] disguiseLabels() {
        return new CharSequence[]{
                getString(R.string.app_name),
                getString(R.string.disguise_app_name),
                getString(R.string.disguise_name_calendar),
                getString(R.string.disguise_name_weather),
                getString(R.string.disguise_name_photos),
                getString(R.string.disguise_name_music)
        };
    }

    private static int disguiseIndex(String optionId) {
        for (int i = 0; i < DISGUISE_IDS.length; i++) {
            if (DISGUISE_IDS[i].equals(optionId)) return i;
        }
        return 0;
    }

    private void showDisguiseIconPicker() {
        String current = container.disguiseIconManager.getSelectedOption();
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.disguise_dialog_title)
                .setSingleChoiceItems(disguiseLabels(), disguiseIndex(current),
                        (dialog, which) -> {
                            dialog.dismiss();
                            if (!container.disguiseIconManager.setOption(DISGUISE_IDS[which])) {
                                Toast.makeText(requireContext(), R.string.disguise_icon_failed,
                                        Toast.LENGTH_LONG).show();
                                return;
                            }
                            updateDisguiseIconButton();
                            Toast.makeText(requireContext(), R.string.disguise_icon_changed,
                                    Toast.LENGTH_LONG).show();
                        })
                .setNegativeButton(android.R.string.cancel, null)
                .show();
    }

    private void updateDisguiseIconButton() {
        if (binding == null) return;
        String selected = container.disguiseIconManager.getSelectedOption();
        binding.btnDisguiseIcon.setText(getString(R.string.settings_disguise_icon)
                + " · " + disguiseLabels()[disguiseIndex(selected)]);
    }

    private void updatePrivacyWindowFlags() {
        if (container.entitlementManager.isScreenShieldEnabled()
                || container.appLockManager.isEnabled()) {
            requireActivity().getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        } else {
            requireActivity().getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
        }
    }

    /** Let the couple pick (or clear) the date they got together. */
    private void openTogetherDatePicker() {
        MaterialDatePicker.Builder<Long> builder = MaterialDatePicker.Builder.datePicker()
                .setTitleText(R.string.settings_together_date_picker_title)
                .setCalendarConstraints(buildDateConstraints());

        // Pre-select the stored date so editing does not start from scratch.
        LocalDate stored = TogetherDateFormat.parse(container.profileManager.getTogetherSince());
        if (stored != null) {
            builder.setSelection(TogetherDateFormat.toUtcMillis(stored));
        }

        MaterialDatePicker<Long> picker = builder.build();
        picker.addOnPositiveButtonClickListener(millis -> {
            LocalDate picked = TogetherDateFormat.fromUtcMillis(millis);
            if (picked == null) return;
            if (picked.isAfter(LocalDate.now())) {
                Toast.makeText(requireContext(), R.string.settings_together_date_invalid,
                        Toast.LENGTH_SHORT).show();
                return;
            }
            container.profileManager.saveTogetherSince(TogetherDateFormat.toIso(picked));
            HapticHelper.confirm(binding.getRoot());
            AnniversaryWidgetProvider.refreshAll(requireContext());
            Toast.makeText(requireContext(), R.string.settings_together_date_saved,
                    Toast.LENGTH_SHORT).show();
            requestPinAnniversaryWidget();
        });

        picker.show(getChildFragmentManager(), "together_date_picker");
    }

    /** Ask the launcher to place the countdown. Already-pinned widgets are only refreshed. */
    private void requestPinAnniversaryWidget() {
        if (!isAdded()) return;
        AppWidgetManager manager = AppWidgetManager.getInstance(requireContext());
        ComponentName component = new ComponentName(requireContext(), AnniversaryWidgetProvider.class);
        if (manager.getAppWidgetIds(component).length > 0) {
            AnniversaryWidgetProvider.refreshAll(requireContext());
            return;
        }
        if (!manager.isRequestPinAppWidgetSupported()
                || !manager.requestPinAppWidget(component, null, null)) {
            Toast.makeText(requireContext(), R.string.widget_pin_unsupported, Toast.LENGTH_LONG).show();
        }
    }

    /** Only dates up to today are selectable: the future cannot be "together since". */
    private static CalendarConstraints buildDateConstraints() {
        return new CalendarConstraints.Builder()
                .setValidator(DateValidatorPointBackward.now())
                .build();
    }

    /** Show the saved together-since date, or a prompt when it has not been set. */
    private void updateTogetherDateUi() {
        if (binding == null) return;
        String iso = container.profileManager.getTogetherSince();
        String display = TogetherDateFormat.display(iso, currentLocale());
        if (display == null) {
            binding.tvTogetherDateValue.setText(R.string.settings_together_date_unset);
            binding.btnSetTogetherDate.setText(R.string.settings_together_date_set);
            binding.tvTogetherDateValue.setOnClickListener(null);
        } else {
            binding.tvTogetherDateValue.setText(display);
            binding.btnSetTogetherDate.setText(R.string.settings_together_date_edit);
            // Tapping the saved date offers to clear it.
            binding.tvTogetherDateValue.setOnClickListener(v -> confirmClearTogetherDate());
        }
    }

    /** Ask before wiping the together-since date. */
    private void confirmClearTogetherDate() {
        HapticHelper.tick(binding.getRoot());
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.settings_together_date_clear)
                .setMessage(R.string.settings_together_date_clear_msg)
                .setNegativeButton(R.string.action_cancel, null)
                .setPositiveButton(R.string.settings_together_date_clear, (d, which) -> {
                    container.profileManager.saveTogetherSince("");
                    AnniversaryWidgetProvider.refreshAll(requireContext());
                    Toast.makeText(requireContext(), R.string.settings_together_date_cleared,
                            Toast.LENGTH_SHORT).show();
                })
                .show();
    }

    /** The locale the app is currently running in, used to localise the date. */
    private Locale currentLocale() {
        LocaleListCompat locales = AppCompatDelegate.getApplicationLocales();
        Locale locale = (!locales.isEmpty()) ? locales.get(0) : Locale.getDefault();
        return locale;
    }

    private void switchLanguage(String languageTag) {
        container.assetLoader.clearCache();
        LocaleManager.switchLanguage(languageTag);
    }

    private void updateLanguageButtonsUi() {
        if (binding == null) return;
        String current = LocaleManager.resolveAssetLangDir();
        binding.btnLangEn.setAlpha("en".equals(current) ? 1.0f : 0.50f);
        binding.btnLangZh.setAlpha("zh".equals(current) ? 1.0f : 0.50f);
        binding.btnLangZhTw.setAlpha("zh_tw".equals(current) ? 1.0f : 0.50f);
        binding.btnLangJa.setAlpha("ja".equals(current) ? 1.0f : 0.50f);
        binding.btnLangKo.setAlpha("ko".equals(current) ? 1.0f : 0.50f);
        binding.btnLangEs.setAlpha("es".equals(current) ? 1.0f : 0.50f);
        binding.btnLangFr.setAlpha("fr".equals(current) ? 1.0f : 0.50f);
        binding.btnLangPt.setAlpha("pt".equals(current) ? 1.0f : 0.50f);
    }

    @Override
    public void onDestroyView() {
        super.onDestroyView();
        hideBackupProgress();
        backupManager = null;
        binding = null;
    }
}
