package com.velvet.couplesgame.ui.vault;

import android.text.InputType;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.FrameLayout;
import androidx.appcompat.app.AlertDialog;
import androidx.fragment.app.Fragment;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.vault.VaultPasswordHasher;

/** Small shared dialogs for the private vault. */
final class VaultDialogs {

    interface PasswordCallback {
        void onPassword(String password);
    }

    interface CancelCallback {
        void onCancel();
    }

    private VaultDialogs() {
    }

    static void promptPassword(Fragment fragment, String title, String hint,
                               PasswordCallback callback, CancelCallback cancelCallback) {
        promptPassword(fragment, title, hint, false, callback, cancelCallback);
    }

    /**
     * @param allowEmpty when true a blank field means "clear the password"; when false the
     *                   dialog keeps itself open and shows a validation error instead.
     */
    static void promptPassword(Fragment fragment, String title, String hint, boolean allowEmpty,
                               PasswordCallback callback, CancelCallback cancelCallback) {
        EditText input = new EditText(fragment.requireContext());
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        input.setHint(hint);
        FrameLayout wrapper = new FrameLayout(fragment.requireContext());
        int padding = (int) (20 * fragment.getResources().getDisplayMetrics().density);
        wrapper.setPadding(padding, padding / 2, padding, 0);
        wrapper.addView(input, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        AlertDialog dialog = new MaterialAlertDialogBuilder(fragment.requireContext())
                .setTitle(title)
                .setView(wrapper)
                .setNegativeButton(R.string.vault_cancel, (dialogInterface, which) -> {
                    if (cancelCallback != null) cancelCallback.onCancel();
                })
                .setPositiveButton(android.R.string.ok, null)
                .create();
        dialog.setOnShowListener(ignored -> dialog.getButton(
                        android.content.DialogInterface.BUTTON_POSITIVE)
                .setOnClickListener(v -> {
                    String password = input.getText() == null ? ""
                            : input.getText().toString();
                    if (VaultPasswordHasher.isBlank(password.toCharArray())) {
                        if (!allowEmpty) {
                            input.requestFocus();
                            input.setError(fragment.getString(
                                    R.string.vault_album_password_required));
                            return;
                        }
                        password = "";
                    }
                    dialog.dismiss();
                    callback.onPassword(password);
                }));
        dialog.setOnCancelListener(ignored -> {
            if (cancelCallback != null) cancelCallback.onCancel();
        });
        dialog.show();
    }
}
