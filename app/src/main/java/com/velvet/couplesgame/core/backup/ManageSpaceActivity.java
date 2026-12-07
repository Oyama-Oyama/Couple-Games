package com.velvet.couplesgame.core.backup;

import android.content.Intent;
import android.os.Bundle;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.app.AppCompatActivity;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.vault.VaultImageCache;
import com.velvet.couplesgame.core.vault.VaultKeyManager;
import com.velvet.couplesgame.databinding.ActivityManageSpaceBinding;
import com.velvet.couplesgame.ui.common.BackupPassphraseDialog;
import com.velvet.couplesgame.ui.common.HapticHelper;
import java.io.File;

/**
 * Shown by the system through {@code android:manageSpaceActivity}. It explains exactly what
 * will be erased, offers a backup first, and only wipes data after an explicit confirmation.
 * Backing out changes nothing.
 */
public class ManageSpaceActivity extends AppCompatActivity {

    private ActivityManageSpaceBinding binding;
    private AppBackupManager backupManager;
    private AlertDialog progressDialog;
    private String pendingPassphrase;
    private boolean busy;

    private final ActivityResultLauncher<String> exportLauncher =
            registerForActivityResult(new ActivityResultContracts.CreateDocument("application/zip"),
                    uri -> {
                        if (uri == null) {
                            pendingPassphrase = null;
                            return;
                        }
                        exportBackup(uri);
                    });

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        binding = ActivityManageSpaceBinding.inflate(getLayoutInflater());
        setContentView(binding.getRoot());

        AppContainer container = ((CouplesGameApp) getApplication()).getContainer();
        backupManager = container == null ? null : new AppBackupManager(this, container);

        binding.btnManageBackup.setOnClickListener(v -> {
            HapticHelper.tick(v);
            if (backupManager == null || busy) return;
            BackupPassphraseDialog.show(this,
                    R.string.settings_backup_passphrase_title,
                    R.string.settings_backup_passphrase_export_msg,
                    true, null, passphrase -> {
                        pendingPassphrase = passphrase;
                        exportLauncher.launch(AppBackupManager.suggestedFileName());
                    });
        });
        binding.btnManageClear.setOnClickListener(v -> {
            HapticHelper.tick(v);
            if (busy) return;
            confirmClear();
        });
        binding.btnManageCancel.setOnClickListener(v -> finish());
    }

    private void exportBackup(android.net.Uri target) {
        String passphrase = pendingPassphrase;
        pendingPassphrase = null;
        if (passphrase == null || backupManager == null) return;
        busy = true;
        setButtonsEnabled(false);
        showProgress(R.string.settings_backup_exporting);
        backupManager.exportToUri(target, passphrase.toCharArray(),
                new AppBackupManager.Callback<AppBackupManager.Summary>() {
                    @Override
                    public void onSuccess(AppBackupManager.Summary summary) {
                        finishBusy();
                        toast(getString(R.string.settings_backup_exported, summary.files));
                    }

                    @Override
                    public void onError(Exception error) {
                        finishBusy();
                        toast(R.string.settings_backup_export_failed);
                    }
                });
    }

    private void finishBusy() {
        busy = false;
        hideProgress();
        setButtonsEnabled(true);
    }

    private void setButtonsEnabled(boolean enabled) {
        binding.btnManageBackup.setEnabled(enabled);
        binding.btnManageClear.setEnabled(enabled);
        binding.btnManageCancel.setEnabled(enabled);
    }

    private void confirmClear() {
        new MaterialAlertDialogBuilder(this)
                .setTitle(R.string.manage_space_clear_confirm_title)
                .setMessage(R.string.manage_space_clear_confirm_body)
                .setNegativeButton(R.string.action_cancel, null)
                .setPositiveButton(R.string.manage_space_clear_confirm, (dialog, which) -> {
                    HapticHelper.tick(binding.btnManageClear);
                    clearAllData();
                })
                .show();
    }

    private void clearAllData() {
        // Remove keys first so a half-deleted vault can never be opened again.
        VaultKeyManager.deleteAllKeys();
        VaultImageCache.clear();

        File dataDir = getDataDir();
        for (String name : new String[]{
                "shared_prefs", "databases", "files", "cache", "no_backup", "app_webview"
        }) {
            deleteRecursively(new File(dataDir, name));
        }

        Intent restart = new Intent(this, RestartActivity.class);
        restart.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        startActivity(restart);
        finishAffinity();
        android.os.Process.killProcess(android.os.Process.myPid());
    }

    private void showProgress(int messageRes) {
        if (progressDialog != null) progressDialog.dismiss();
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        int padding = Math.round(20 * getResources().getDisplayMetrics().density);
        layout.setPadding(padding, padding, padding, padding);
        TextView label = new TextView(this);
        label.setText(messageRes);
        layout.addView(label, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        progressDialog = new MaterialAlertDialogBuilder(this)
                .setView(layout)
                .setCancelable(false)
                .create();
        progressDialog.show();
    }

    private void hideProgress() {
        if (progressDialog != null) {
            progressDialog.dismiss();
            progressDialog = null;
        }
    }

    private void toast(int res) {
        android.widget.Toast.makeText(this, res, android.widget.Toast.LENGTH_LONG).show();
    }

    private void toast(String text) {
        android.widget.Toast.makeText(this, text, android.widget.Toast.LENGTH_LONG).show();
    }

    private static void deleteRecursively(File file) {
        if (file == null || !file.exists()) return;
        if (file.isDirectory()) {
            File[] children = file.listFiles();
            if (children != null) {
                for (File child : children) deleteRecursively(child);
            }
        }
        //noinspection ResultOfMethodCallIgnored
        file.delete();
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        hideProgress();
    }
}
