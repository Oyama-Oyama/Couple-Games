package com.velvet.couplesgame.core.vault;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertThrows;

import java.io.IOException;
import org.junit.Test;

public class VaultPortableKeyTest {

    @Test
    public void wrappedKeyRoundTripsWithPassphrase() throws Exception {
        byte[] master = new byte[32];
        for (int i = 0; i < master.length; i++) master[i] = (byte) (i * 7 + 3);
        byte[] blob = VaultPortableKey.wrap(master, "correct horse".toCharArray());
        byte[] restored = VaultPortableKey.unwrap(blob, "correct horse".toCharArray());
        assertArrayEquals(master, restored);
    }

    @Test
    public void wrongPassphraseDoesNotLeakKey() throws Exception {
        byte[] master = new byte[32];
        byte[] blob = VaultPortableKey.wrap(master, "right-passphrase".toCharArray());
        assertThrows(IOException.class,
                () -> VaultPortableKey.unwrap(blob, "wrong-passphrase".toCharArray()));
    }

    @Test
    public void shortPassphraseIsRejected() {
        assertThrows(IOException.class,
                () -> VaultPortableKey.wrap(new byte[32], "12345".toCharArray()));
    }
}
