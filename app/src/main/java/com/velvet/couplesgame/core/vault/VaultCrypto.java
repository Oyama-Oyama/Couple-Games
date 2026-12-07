package com.velvet.couplesgame.core.vault;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInput;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.RandomAccessFile;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import javax.crypto.Cipher;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/**
 * Chunked AES-256-GCM container used by the private vault.
 *
 * <p>Every stored photo or video is wrapped in this container and written with an
 * unremarkable {@code .dat} suffix, so the bytes never look like media and cannot be
 * picked up by the system gallery index.
 *
 * <p>Container layout (all integers big-endian):
 * <pre>
 *   magic     4 bytes  "VLT1"
 *   version   1 byte
 *   flags     1 byte
 *   chunkSize 4 bytes  plaintext bytes per chunk
 *   plainSize 8 bytes  total plaintext length
 *   nonceSeed 12 bytes random seed for per-chunk nonces
 *   chunks    each = min(chunkSize, remaining) plaintext + 16 byte GCM tag
 * </pre>
 *
 * <p>Each chunk is sealed independently with a nonce derived from the seed and the chunk
 * index, with the header bytes and chunk index bound as additional authenticated data.
 * That allows random access: a video player can seek to any byte and only decrypt the
 * chunk it needs, so playback streams without ever writing plaintext to disk.
 */
public final class VaultCrypto {

    public static final byte[] MAGIC = new byte[]{'V', 'L', 'T', '1'};
    public static final int VERSION = 1;
    public static final int TAG_BYTES = 16;
    public static final int NONCE_BYTES = 12;
    public static final int DEFAULT_CHUNK_SIZE = 64 * 1024;
    public static final int MAX_CHUNK_SIZE = 4 * 1024 * 1024;
    /** magic + version + flags + chunkSize + plainSize + nonceSeed */
    public static final int HEADER_BYTES = 4 + 1 + 1 + 4 + 8 + NONCE_BYTES;

    private static final SecureRandom RANDOM = new SecureRandom();

    private VaultCrypto() {
    }

    public static final class Header {
        public final int version;
        public final int flags;
        public final int chunkSize;
        public final long plainSize;
        public final byte[] nonceSeed;

        public Header(int version, int flags, int chunkSize, long plainSize, byte[] nonceSeed) {
            this.version = version;
            this.flags = flags;
            this.chunkSize = chunkSize;
            this.plainSize = plainSize;
            this.nonceSeed = nonceSeed;
        }
    }

    public static Header newHeader(long plainSize) {
        return newHeader(plainSize, DEFAULT_CHUNK_SIZE);
    }

    public static Header newHeader(long plainSize, int chunkSize) {
        if (plainSize < 0) throw new IllegalArgumentException("plainSize < 0");
        if (chunkSize < 1024 || chunkSize > MAX_CHUNK_SIZE) {
            throw new IllegalArgumentException("chunkSize out of range");
        }
        byte[] seed = new byte[NONCE_BYTES];
        RANDOM.nextBytes(seed);
        return new Header(VERSION, 0, chunkSize, plainSize, seed);
    }

    public static long chunkCount(Header header) {
        if (header.plainSize == 0) return 0;
        return (header.plainSize + header.chunkSize - 1) / header.chunkSize;
    }

    public static int chunkPlainLength(Header header, long index) {
        long start = index * (long) header.chunkSize;
        if (start >= header.plainSize) return 0;
        return (int) Math.min(header.chunkSize, header.plainSize - start);
    }

    public static int chunkCipherLength(Header header, long index) {
        int plain = chunkPlainLength(header, index);
        return plain == 0 ? 0 : plain + TAG_BYTES;
    }

    /** Absolute file offset of a chunk, assuming the container starts at {@code baseOffset}. */
    public static long chunkOffset(Header header, long index, long baseOffset) {
        return baseOffset + HEADER_BYTES + index * ((long) header.chunkSize + TAG_BYTES);
    }

    public static void writeHeader(OutputStream out, Header header) throws IOException {
        DataOutputStream data = new DataOutputStream(out);
        data.write(MAGIC);
        data.writeByte(header.version);
        data.writeByte(header.flags);
        data.writeInt(header.chunkSize);
        data.writeLong(header.plainSize);
        data.write(header.nonceSeed);
        data.flush();
    }

    public static byte[] headerBytes(Header header) throws IOException {
        ByteArrayOutputStream buffer = new ByteArrayOutputStream(HEADER_BYTES);
        writeHeader(buffer, header);
        return buffer.toByteArray();
    }

    public static Header readHeader(DataInput in) throws IOException {
        byte[] magic = new byte[4];
        in.readFully(magic);
        for (int i = 0; i < MAGIC.length; i++) {
            if (magic[i] != MAGIC[i]) throw new IOException("not a vault container");
        }
        int version = in.readUnsignedByte();
        if (version != VERSION) throw new IOException("unsupported vault version " + version);
        int flags = in.readUnsignedByte();
        int chunkSize = in.readInt();
        long plainSize = in.readLong();
        if (chunkSize < 1024 || chunkSize > MAX_CHUNK_SIZE || plainSize < 0) {
            throw new IOException("corrupt vault header");
        }
        byte[] seed = new byte[NONCE_BYTES];
        in.readFully(seed);
        return new Header(version, flags, chunkSize, plainSize, seed);
    }

    public static void encrypt(InputStream plain, long plainSize, OutputStream out, SecretKey key)
            throws IOException {
        encrypt(plain, plainSize, out, key, newHeader(plainSize));
    }

    public static void encrypt(InputStream plain, long plainSize, OutputStream out, SecretKey key,
                               Header header) throws IOException {
        if (plainSize != header.plainSize) throw new IOException("plainSize mismatch");
        writeHeader(out, header);
        byte[] buffer = new byte[header.chunkSize];
        long remaining = plainSize;
        long index = 0;
        while (remaining > 0) {
            int length = (int) Math.min(header.chunkSize, remaining);
            readFully(plain, buffer, length);
            byte[] sealed = seal(key, header, index, buffer, length);
            out.write(sealed);
            remaining -= length;
            index++;
        }
        out.flush();
    }

    public static void decrypt(InputStream container, OutputStream out, SecretKey key)
            throws IOException {
        Header header = readHeader(new DataInputStream(container));
        byte[] buffer = new byte[header.chunkSize + TAG_BYTES];
        long remaining = header.plainSize;
        long index = 0;
        while (remaining > 0) {
            int plainLength = (int) Math.min(header.chunkSize, remaining);
            int sealedLength = plainLength + TAG_BYTES;
            readFully(container, buffer, sealedLength);
            out.write(open(key, header, index, buffer, sealedLength));
            remaining -= plainLength;
            index++;
        }
        out.flush();
    }

    /**
     * Re-wraps a container with a different key while keeping only one chunk of plaintext
     * in memory at a time. Used by the device-to-device transfer so neither side ever
     * writes a decrypted file.
     */
    public static long transcode(InputStream sourceContainer, SecretKey sourceKey,
                                 OutputStream targetContainer, SecretKey targetKey)
            throws IOException {
        DataInputStream in = new DataInputStream(sourceContainer);
        Header source = readHeader(in);
        Header target = newHeader(source.plainSize, source.chunkSize);
        writeHeader(targetContainer, target);

        byte[] sealed = new byte[source.chunkSize + TAG_BYTES];
        long remaining = source.plainSize;
        long index = 0;
        while (remaining > 0) {
            int plainLength = (int) Math.min(source.chunkSize, remaining);
            int sealedLength = plainLength + TAG_BYTES;
            readFully(in, sealed, sealedLength);
            byte[] plain = open(sourceKey, source, index, sealed, sealedLength);
            targetContainer.write(seal(targetKey, target, index, plain, plain.length));
            remaining -= plainLength;
            index++;
        }
        targetContainer.flush();
        return source.plainSize;
    }

    /** Random-access decryption of one chunk, used by the streaming video DataSource. */
    public static byte[] readChunk(RandomAccessFile file, Header header, SecretKey key, long index)
            throws IOException {
        int sealedLength = chunkCipherLength(header, index);
        if (sealedLength <= 0) return new byte[0];
        byte[] sealed = new byte[sealedLength];
        file.seek(chunkOffset(header, index, 0));
        file.readFully(sealed);
        return open(key, header, index, sealed, sealedLength);
    }

    /**
     * Streaming decryption with only one chunk in memory. Lets BitmapFactory decode large
     * originals without ever holding the whole ciphertext and the whole plaintext at once.
     */
    public static InputStream openDecryptingStream(InputStream container, SecretKey key)
            throws IOException {
        return new DecryptingStream(container, key);
    }

    private static final class DecryptingStream extends InputStream {
        private final DataInputStream input;
        private final SecretKey key;
        private final Header header;
        private final byte[] sealed;
        private byte[] plain = new byte[0];
        private int position;
        private long index;
        private long remaining;

        DecryptingStream(InputStream container, SecretKey key) throws IOException {
            this.input = new DataInputStream(container);
            this.key = key;
            this.header = readHeader(this.input);
            this.sealed = new byte[header.chunkSize + TAG_BYTES];
            this.remaining = header.plainSize;
        }

        @Override
        public int read() throws IOException {
            byte[] one = new byte[1];
            int count = read(one, 0, 1);
            return count < 0 ? -1 : (one[0] & 0xFF);
        }

        @Override
        public int read(byte[] target, int offset, int length) throws IOException {
            if (length == 0) return 0;
            while (position >= plain.length) {
                if (remaining <= 0) return -1;
                int plainLength = (int) Math.min(header.chunkSize, remaining);
                int sealedLength = plainLength + TAG_BYTES;
                readFully(input, sealed, sealedLength);
                plain = open(key, header, index, sealed, sealedLength);
                position = 0;
                remaining -= plainLength;
                index++;
            }
            int count = Math.min(length, plain.length - position);
            System.arraycopy(plain, position, target, offset, count);
            position += count;
            return count;
        }

        @Override
        public int available() {
            long buffered = plain.length - position + remaining;
            return (int) Math.min(Integer.MAX_VALUE, buffered);
        }

        @Override
        public void close() throws IOException {
            input.close();
        }
    }

    public static byte[] decryptAll(InputStream container, SecretKey key, long maxBytes)
            throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        Header header = readHeader(new DataInputStream(container));
        if (header.plainSize > maxBytes) throw new IOException("container exceeds size limit");
        decryptBody(container, header, out, key);
        return out.toByteArray();
    }

    private static void decryptBody(InputStream container, Header header, OutputStream out,
                                    SecretKey key) throws IOException {
        byte[] buffer = new byte[header.chunkSize + TAG_BYTES];
        long remaining = header.plainSize;
        long index = 0;
        while (remaining > 0) {
            int plainLength = (int) Math.min(header.chunkSize, remaining);
            int sealedLength = plainLength + TAG_BYTES;
            readFully(container, buffer, sealedLength);
            out.write(open(key, header, index, buffer, sealedLength));
            remaining -= plainLength;
            index++;
        }
    }

    public static byte[] decryptAll(byte[] container, SecretKey key) throws IOException {
        return decryptAll(new ByteArrayInputStream(container), key, 128L * 1024L * 1024L);
    }

    public static byte[] encryptToBytes(byte[] plain, SecretKey key) throws IOException {
        Header header = newHeader(plain.length);
        ByteArrayOutputStream out = new ByteArrayOutputStream(
                HEADER_BYTES + plain.length + TAG_BYTES);
        encrypt(new ByteArrayInputStream(plain), plain.length, out, key, header);
        return out.toByteArray();
    }

    public static byte[] open(SecretKey key, Header header, long index, byte[] sealed, int length)
            throws IOException {
        try {
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.DECRYPT_MODE, key, new GCMParameterSpec(TAG_BYTES * 8,
                    nonce(header, index)));
            cipher.updateAAD(aad(header, index));
            return cipher.doFinal(sealed, 0, length);
        } catch (GeneralSecurityException e) {
            throw new IOException("vault chunk authentication failed", e);
        }
    }

    public static byte[] seal(SecretKey key, Header header, long index, byte[] plain, int length)
            throws IOException {
        try {
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.ENCRYPT_MODE, key, new GCMParameterSpec(TAG_BYTES * 8,
                    nonce(header, index)));
            cipher.updateAAD(aad(header, index));
            return cipher.doFinal(plain, 0, length);
        } catch (GeneralSecurityException e) {
            throw new IOException("vault chunk encryption failed", e);
        }
    }

    private static byte[] nonce(Header header, long index) {
        byte[] nonce = new byte[NONCE_BYTES];
        // 64-bit random prefix per container plus a 32-bit chunk counter: unique per
        // (file, chunk) with negligible collision probability, and seek-friendly.
        System.arraycopy(header.nonceSeed, 0, nonce, 0, 8);
        for (int i = 0; i < 4; i++) {
            nonce[11 - i] = (byte) (index >>> (8 * i));
        }
        return nonce;
    }

    private static byte[] aad(Header header, long index) {
        byte[] aad = new byte[MAGIC.length + 6 + 8 + 8];
        System.arraycopy(MAGIC, 0, aad, 0, MAGIC.length);
        int offset = MAGIC.length;
        aad[offset] = (byte) (header.version);
        aad[offset + 1] = (byte) (header.flags);
        for (int i = 0; i < 4; i++) {
            aad[offset + 2 + i] = (byte) (header.chunkSize >>> (8 * (3 - i)));
        }
        offset += 6;
        for (int i = 0; i < 8; i++) {
            aad[offset + i] = (byte) (header.plainSize >>> (8 * (7 - i)));
        }
        offset += 8;
        for (int i = 0; i < 8; i++) {
            aad[offset + i] = (byte) (index >>> (8 * (7 - i)));
        }
        return aad;
    }

    static void readFully(InputStream in, byte[] buffer, int length) throws IOException {
        int offset = 0;
        while (offset < length) {
            int read = in.read(buffer, offset, length - offset);
            if (read < 0) throw new EOFException("vault container truncated");
            offset += read;
        }
    }
}
