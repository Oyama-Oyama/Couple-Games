package com.velvet.couplesgame.core.vault;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.security.SecureRandom;
import javax.crypto.spec.SecretKeySpec;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

public class VaultCryptoTest {

    @Rule
    public final TemporaryFolder temporaryFolder = new TemporaryFolder();

    private static final SecretKeySpec KEY_A = key((byte) 0x11);
    private static final SecretKeySpec KEY_B = key((byte) 0x22);

    private static SecretKeySpec key(byte fill) {
        byte[] bytes = new byte[32];
        for (int i = 0; i < bytes.length; i++) bytes[i] = fill;
        return new SecretKeySpec(bytes, "AES");
    }

    private static byte[] random(int size) {
        byte[] bytes = new byte[size];
        new SecureRandom().nextBytes(bytes);
        return bytes;
    }

    private static byte[] encrypt(byte[] plain, SecretKeySpec key) throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        VaultCrypto.encrypt(new ByteArrayInputStream(plain), plain.length, out, key);
        return out.toByteArray();
    }

    @Test
    public void roundTripAcrossChunkBoundaries() throws Exception {
        int[] sizes = {0, 1, 1023, 1024, 65535, 65536, 65537, 200_000};
        for (int size : sizes) {
            byte[] plain = random(size);
            byte[] container = encrypt(plain, KEY_A);
            byte[] decrypted = VaultCrypto.decryptAll(container, KEY_A);
            assertArrayEquals("size " + size, plain, decrypted);
        }
    }

    @Test
    public void containerUsesMeaninglessSuffixAndHeader() throws Exception {
        byte[] container = encrypt(random(4096), KEY_A);
        assertTrue(container.length > VaultCrypto.HEADER_BYTES);
        VaultCrypto.Header header = VaultCrypto.readHeader(
                new DataInputStream(new ByteArrayInputStream(container)));
        assertEquals(4096, header.plainSize);
        assertEquals(VaultCrypto.VERSION, header.version);
        assertEquals(VaultCrypto.DEFAULT_CHUNK_SIZE, header.chunkSize);
    }

    @Test
    public void randomAccessChunkReadsMatchPlaintext() throws Exception {
        byte[] plain = random(200_000);
        byte[] container = encrypt(plain, KEY_A);
        File file = temporaryFolder.newFile("item.dat");
        try (FileOutputStream out = new FileOutputStream(file)) {
            out.write(container);
        }

        try (RandomAccessFile raf = new RandomAccessFile(file, "r")) {
            VaultCrypto.Header header = VaultCrypto.readHeader(raf);
            long chunks = VaultCrypto.chunkCount(header);
            assertEquals(4, chunks);
            for (long index = 0; index < chunks; index++) {
                byte[] decrypted = VaultCrypto.readChunk(raf, header, KEY_A, index);
                int expectedLength = VaultCrypto.chunkPlainLength(header, index);
                assertEquals(expectedLength, decrypted.length);
                int offset = (int) (index * header.chunkSize);
                for (int i = 0; i < expectedLength; i++) {
                    assertEquals(plain[offset + i], decrypted[i]);
                }
            }
        }
    }

    @Test
    public void tamperedChunkIsRejected() throws Exception {
        byte[] container = encrypt(random(10_000), KEY_A);
        container[VaultCrypto.HEADER_BYTES + 5] ^= 0x01;
        try {
            VaultCrypto.decryptAll(container, KEY_A);
            fail("tampered container must not decrypt");
        } catch (IOException expected) {
            assertNotNull(expected.getMessage());
        }
    }

    @Test
    public void wrongKeyIsRejected() throws Exception {
        byte[] container = encrypt(random(5000), KEY_A);
        try {
            VaultCrypto.decryptAll(container, KEY_B);
            fail("a different key must not decrypt");
        } catch (IOException expected) {
            // expected: GCM authentication failure
        }
    }

    @Test
    public void nonVaultBytesAreRejected() {
        try {
            VaultCrypto.decryptAll(random(128), KEY_A);
            fail("random bytes must not parse as a vault container");
        } catch (IOException expected) {
            assertFalse(expected.getMessage() == null);
        }
    }

    @Test
    public void transcodeRewrapsWithANewKeyWithoutLosingData() throws Exception {
        byte[] plain = random(150_000);
        byte[] source = encrypt(plain, KEY_A);
        ByteArrayOutputStream target = new ByteArrayOutputStream();
        long plainSize = VaultCrypto.transcode(new ByteArrayInputStream(source), KEY_A,
                target, KEY_B);
        assertEquals(plain.length, plainSize);

        byte[] decrypted = VaultCrypto.decryptAll(target.toByteArray(), KEY_B);
        assertArrayEquals(plain, decrypted);

        try {
            VaultCrypto.decryptAll(target.toByteArray(), KEY_A);
            fail("the transcoded package must need the transfer key");
        } catch (IOException expected) {
            // expected
        }
    }

    @Test
    public void encryptToBytesRoundTripsThumbnails() throws Exception {
        byte[] thumb = random(2048);
        byte[] container = VaultCrypto.encryptToBytes(thumb, KEY_A);
        assertArrayEquals(thumb, VaultCrypto.decryptAll(container, KEY_A));
    }
}
