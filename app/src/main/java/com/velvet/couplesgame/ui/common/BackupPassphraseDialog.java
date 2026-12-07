package com.velvet.couplesgame.ui.common;

import android.content.Context;
import android.text.InputType;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.LinearLayout;
import androidx.appcompat.app.AlertDialog;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.velvet.couplesgame.R;

/** Small password dialog used by the backup export/import flows. */
public final class BackupPassphraseDialog {

    public interface Listener {
        void onPassphrase(String passphrase);
    }

    private BackupPassphraseDialog() {
    }

    public static void show(Context context, int titleRes, int messageRes, boolean confirmField,
                            Runnable onCancel, Listener listener) {
        int padding = Math.round(20 * context.getResources().getDisplayMetrics().density);
        LinearLayout layout = new LinearLayout(context);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setPadding(padding, padding / 2, padding, 0);

        EditText first = passwordField(context);
        first.setHint(R.string.backup_passphrase_hint);
        layout.addView(first, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        EditText second = null;
        if (confirmField) {
            second = passwordField(context);
            second.setHint(R.string.backup_passphrase_confirm_hint);
            LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            params.topMargin = padding / 2;
            layout.addView(second, params);
        }
        final EditText confirmation = second;

        AlertDialog dialog = new MaterialAlertDialogBuilder(context)
                .setTitle(titleRes)
                .setMessage(messageRes)
                .setView(layout)
                .setNegativeButton(R.string.action_cancel,
                        (d, which) -> {
                            if (onCancel != null) onCancel.run();
                        })
                .setPositiveButton(R.string.backup_passphrase_continue, null)
                .create();
        dialog.setOnCancelListener(d -> {
            if (onCancel != null) onCancel.run();
        });
        dialog.setOnShowListener(d -> dialog.getButton(AlertDialog.BUTTON_POSITIVE)
                .setOnClickListener(v -> {
                    String passphrase = first.getText().toString();
                    if (passphrase.length() < 6) {
                        first.setError(context.getString(R.string.backup_passphrase_too_short));
                        return;
                    }
                    if (confirmation != null
                            && !passphrase.contentEquals(confirmation.getText())) {
                        confirmation.setError(context.getString(R.string.backup_passphrase_mismatch));
                        return;
                    }
                    dialog.dismiss();
                    listener.onPassphrase(passphrase);
                }));
        dialog.show();
    }

    private static EditText passwordField(Context context) {
        EditText field = new EditText(context);
        field.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        field.setSingleLine(true);
        return field;
    }
}
