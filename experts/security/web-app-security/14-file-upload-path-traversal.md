# File Upload & Path Traversal

> **Category**: web-app-security · **Stack**: Web · **OWASP/CWE**: OWASP Top 10:2025 A05 Injection / A01 Broken Access Control, CWE-22 (Path Traversal), CWE-23 (Relative Path Traversal), CWE-434 (Unrestricted Upload of File with Dangerous Type) · **Severity**: Critical · **Investing-relevance**: An avatar/import-CSV upload that writes attacker-named files, or an archive extractor that honors `../` entries, can overwrite config, plant a web shell, or read the Supabase service-role secret — turning a cosmetic feature into RCE or full-database compromise.

## Profile

### What It Is

Two closely related bug classes that frequently appear together on any feature that accepts files.

**Path / directory traversal (CWE-22, CWE-23)** is supplying input — a filename, a path parameter, an archive entry name — that contains `../` (or absolute paths, or encoded variants) to escape an intended base directory and read or write files elsewhere on the host. The root cause is building a filesystem path by concatenating untrusted input and then operating on it without canonicalizing and re-checking that the resolved path is still inside the allowed root.

**Unrestricted / unsafe file upload (CWE-434)** is accepting a file whose type, content, name, or destination the attacker controls, and then storing or serving it in a way that lets them execute code, overwrite data, or abuse downstream consumers. The danger is rarely "a file got saved" — it is *where* it is saved, *under what name*, *with what content-type when served*, and *who executes it next*.

**Zip-Slip** is the canonical fusion: a crafted archive (`.zip`, `.tar`, `.tar.gz`, `.7z`) contains entries whose names are `../../../etc/cron.d/evil` or symlinks pointing outside the extraction target. A naive extractor writes each entry to `join(targetDir, entry.name)` and the `../` walks out of the sandbox — overwriting arbitrary files and, on many systems, achieving RCE.

These are not exotic. They show up the moment a feature does any of: save an upload using its client-supplied name, serve a download by path parameter, extract a user-supplied archive, or fetch/include a file by a name derived from input.

### Why It Matters (impact / blast radius)

- **Remote code execution.** Upload a `.php`/`.jsp`/`.aspx` (or Node/Python script in a route that executes it) into a web-served directory and request it; or Zip-Slip a file into a startup/cron/autoload path. CWE-434 and Zip-Slip are common RCE roots.
- **Arbitrary file read.** Traversal in a download/preview endpoint (`?file=../../.env`) leaks secrets — in the investing stack that is `FULLSCAN_SECRET`, the Supabase `service_role` key, `portfolio_state.json`, or `.env` API keys.
- **Arbitrary file write / overwrite.** Traversal in an upload destination or archive extractor lets an attacker clobber config, application code, SSH `authorized_keys`, or scheduled-job definitions.
- **Stored XSS / content smuggling.** An uploaded `.svg` or `.html` served from the app origin with a sniffable content-type executes script in your origin (see 08-xss).
- **Denial of service.** Zip bombs (massive decompression ratio), pixel-flood images, and unbounded upload size exhaust memory/disk.
- **Pivot to other users.** A file written to a predictable path under another tenant's prefix, or served cross-tenant, breaks isolation.

Because the file is *persisted*, the blast radius is durable: one successful upload can be re-triggered indefinitely.

### Where It Appears (affected stacks/components)

- Profile avatars, document/CSV/Excel import, logo/image uploads, attachments, rich-text image embeds.
- Archive extraction: plugin/theme installers, "import project," backup restore, any `unzip`/`tar -x`/library `Unarchive()` on user input.
- Download/preview/export endpoints that take a path, filename, key, or id (`/files/:name`, `?path=`, `?template=`).
- File-name templating, `Content-Disposition` headers, server-side `include`/`require`/`readFile` driven by input.
- Edge/serverless quirks: Cloudflare Workers have no local filesystem, which removes classic disk traversal, but the same logic moves into **R2/S3 object keys** — `join("uploads/", userKey)` with `userKey = "../other-tenant/secret"` is the same bug against object storage.

### Key References (OWASP/CWE/CVE IDs)

- **OWASP Top 10:2025 A05 — Injection** (path/command building from untrusted input) and **A01 — Broken Access Control** (traversal as an access-control bypass; SSRF/CWE-918 also folds into A01 in 2025).
- **CWE-22** — Improper Limitation of a Pathname to a Restricted Directory ("Path Traversal").
- **CWE-23** — Relative Path Traversal.
- **CWE-434** — Unrestricted Upload of File with Dangerous Type.
- **CWE-36 / CWE-73** — Absolute Path Traversal / External Control of File Name or Path.
- OWASP File Upload Cheat Sheet and Input Validation Cheat Sheet (links below).

## Attack Surface & Techniques

### Attack Vectors

1. **Traversal sequences in a filename or path param.** `../`, `..\\`, encoded forms (`%2e%2e%2f`, `%252e%252e%252f` double-encoded, overlong UTF-8, `..%c0%af`), and absolute paths (`/etc/passwd`, `C:\Windows\...`). Stripping a single `../` is bypassed by `....//` (which collapses back to `../`).
2. **Zip-Slip via archive entry names.** Entry name = `../../var/www/html/shell.php`. The extractor concatenates and writes outside the target.
3. **Symlink escape in archives/uploads.** An archive entry is a symlink to `/etc` (or `../../`); extraction follows it and subsequent writes land outside. This is exactly the 7-Zip CVE-2025-11002 class.
4. **Type confusion / polyglots.** A file with an image extension but PHP/HTML/SVG content; a valid GIF header prepended to a script (GIFAR-style); content-type header lies about the body.
5. **Double extension & parser quirks.** `avatar.php.png`, `avatar.php%00.png` (null byte, legacy), trailing dots/spaces on Windows, case tricks (`.PHP`).
6. **Content-type sniffing.** Browser MIME-sniffs an uploaded `.txt` containing `<script>` as HTML and executes it when served without `X-Content-Type-Options: nosniff` — especially dangerous when served from the app's own origin.
7. **Decompression bombs.** A 42 KB zip that expands to petabytes; a 1×1-declared PNG that decodes to gigabytes.
8. **SSRF/file-scheme via "upload by URL"** — `file:///etc/passwd` or internal URLs passed to a server-side fetcher (see 10-ssrf, A01).

### Real-World Examples / CVEs

- **CVE-2025-11002 (7-Zip)** — Zip-Slip / symlink path-traversal during extraction leading to RCE, CVSS 7.0. The flaw lets a crafted archive write outside the intended directory. Patched in **7-Zip 25.00** (released 2025-07-05); upgrading to **25.01** is recommended. *Sources differ on whether the fix first landed in 25.00 or 25.01 — treat 25.00 as the minimum patched line and prefer 25.01.* Companion advisory: **CVE-2025-11001**.
- **CVE-2025-3445 (Go `mholt/archiver`)** — Zip-Slip in the library's `Unarchive()` path: archive entries with `../` write outside the destination. Mitigation is to validate each entry path and/or move to a maintained successor and re-check extraction.
- **CVE-2024-57728 (SimpleHelp)** — Zip-Slip path traversal leading to RCE; demonstrates the same archive-entry concatenation bug in a commercial product.

The pattern across all three is identical: trust the archive entry's *declared* name and write to it. The fix is identical too — canonicalize and bound-check every entry before writing, and refuse symlinks.

> I cite only CVEs I am confident are real. For framework- or library-specific upload CVEs not listed here, verify the exact id and fixed version in the vendor advisory before acting — the class-level mitigations below protect you regardless of any single CVE.

### Threat Model (who, what, severity)

- **Who** — any user who can reach an upload, archive-import, or file-serving endpoint. Often unauthenticated (public avatar/contact-form uploads) or low-privilege; no special access is needed beyond hitting the feature.
- **What they need** — one endpoint that (a) trusts a client filename/path, (b) extracts an archive without bounding entries, or (c) serves uploads from the app origin with a guessable/sniffable type.
- **Severity** — **High to Critical.** Write-primitive traversal and Zip-Slip routinely yield RCE; read-primitive traversal yields secret disclosure (in this stack, service-role key → full DB). Even "just" a stored-XSS SVG is High when served same-origin.

## Mitigations

### Primary Defenses

- [ ] **Never trust the client-supplied filename.** Generate your own storage key (UUID/hash); keep the original name only as a *displayed* metadata field, never as a filesystem/object path.
- [ ] **Canonicalize and bound-check every path.** Resolve to an absolute real path and verify with a prefix/`relative()` check that it stays inside the allowed base directory; reject `..`, absolute paths, and anything that resolves outside.
- [ ] **Validate file content by magic bytes, not just extension or `Content-Type`.** Sniff the real type from the leading bytes and allow-list it; both the extension and the declared content-type are attacker-controlled.
- [ ] **Enforce strict size limits** (per file and aggregate) before and during reading the body; stream, don't buffer untrusted files whole.
- [ ] **Harden archive extraction (Zip-Slip):** validate each entry's resolved path is inside the target, refuse absolute paths and `..`, refuse symlinks/hardlinks, cap total uncompressed size and entry count, and bound the compression ratio (zip-bomb defense).
- [ ] **Store uploads outside the web root / outside any executable path,** ideally in object storage (R2/S3/Supabase Storage), never on a path the app server will execute or `include`.
- [ ] **Serve user files from a separate, cookieless origin** (e.g., `usercontent.example.com` / R2 custom domain) so even an executable file cannot run in the app's security context.
- [ ] **Always send `X-Content-Type-Options: nosniff`** and an explicit, allow-listed `Content-Type`, plus `Content-Disposition: attachment` for non-renderable types.
- [ ] **Use short-lived signed URLs** for upload and download instead of proxying bytes through your app or exposing a public bucket.
- [ ] **Scan uploads with antivirus/malware engines** out-of-band before the file is made available.

### Secure Code Patterns

**Path traversal in a download endpoint** — concatenation vs. canonical bound-check (Node/Next.js route handler):

```typescript
// BAD: user-controlled name is joined onto a base dir and read directly
import { readFile } from "node:fs/promises";
import path from "node:path";

export async function GET(req: Request) {
  const name = new URL(req.url).searchParams.get("file")!; // "../../.env"
  const data = await readFile(path.join("/srv/uploads", name)); // escapes the dir
  return new Response(data);
}
```

```typescript
// GOOD: resolve, then assert the real path stays inside the base directory
import { readFile, realpath } from "node:fs/promises";
import path from "node:path";

const BASE = "/srv/uploads";

export async function GET(req: Request) {
  const raw = new URL(req.url).searchParams.get("file") ?? "";
  // strip any directory components the client tried to smuggle
  const candidate = path.join(BASE, path.basename(raw));
  const resolved = path.resolve(candidate);
  // path.relative must not start with ".." and must not be absolute
  const rel = path.relative(BASE, resolved);
  if (rel.startsWith("..") || path.isAbsolute(rel)) {
    return new Response("Forbidden", { status: 403 });
  }
  // realpath defeats symlink escape; wrap in try/catch for missing files
  const real = await realpath(resolved);
  if (path.relative(BASE, real).startsWith("..")) {
    return new Response("Forbidden", { status: 403 });
  }
  return new Response(await readFile(real));
}
```

**Zip-Slip-safe extraction** — bound every entry before writing:

```typescript
// BAD: trust the archive entry name and write to it
for (const entry of archive.entries) {
  await writeFile(path.join(destDir, entry.name), entry.data); // ../../ escapes
}
```

```typescript
// GOOD: canonicalize each entry, refuse traversal, absolute paths, and symlinks
import path from "node:path";

function safeJoin(destDir: string, entryName: string): string {
  const target = path.resolve(destDir, entryName);
  const rel = path.relative(destDir, target);
  if (rel === "" || rel === ".." || rel.startsWith(".." + path.sep) || path.isAbsolute(rel)) {
    throw new Error(`Zip-Slip blocked: ${entryName}`);
  }
  return target;
}

let total = 0;
const MAX_TOTAL = 200 * 1024 * 1024; // cap uncompressed size (zip-bomb defense)
for (const entry of archive.entries) {
  if (entry.isSymlink || entry.isHardlink) throw new Error("link entry rejected");
  total += entry.uncompressedSize;
  if (total > MAX_TOTAL) throw new Error("archive too large");
  const dest = safeJoin(destDir, entry.name); // throws on escape
  await writeFile(dest, entry.data);
}
```

**Upload validation** — extension-only vs. magic-byte + size + generated key:

```typescript
// BAD: trusts the extension and the client's Content-Type, keeps the client name
const ext = file.name.split(".").pop();
if (ext === "png") await save(`/var/www/uploads/${file.name}`, file); // RCE-prone
```

```typescript
// GOOD: sniff real type, allow-list it, cap size, store under a generated key
import { fileTypeFromBuffer } from "file-type"; // reads magic bytes
import { randomUUID } from "node:crypto";

const ALLOWED = new Map([
  ["image/png", "png"],
  ["image/jpeg", "jpg"],
  ["image/webp", "webp"],
]);
const MAX_BYTES = 5 * 1024 * 1024;

export async function storeAvatar(file: File) {
  if (file.size > MAX_BYTES) throw new Error("file too large");
  const bytes = Buffer.from(await file.arrayBuffer());
  const sniffed = await fileTypeFromBuffer(bytes); // ignore file.name / file.type
  if (!sniffed || !ALLOWED.has(sniffed.mime)) throw new Error("type not allowed");
  const ext = ALLOWED.get(sniffed.mime)!;
  const key = `avatars/${randomUUID()}.${ext}`; // we control the path, not the user
  // upload to object storage with an explicit content-type and nosniff on serve
  await bucket.put(key, bytes, { httpMetadata: { contentType: sniffed.mime } });
  return key;
}
```

**Supabase Storage signed URLs** — scope writes/reads to short-lived, server-issued URLs instead of a public bucket:

```typescript
// GOOD: server (service_role) issues a time-limited signed UPLOAD url for a
// path the SERVER chooses; the client never names the object key.
const objectKey = `avatars/${user.id}/${crypto.randomUUID()}.png`;
const { data } = await supabaseAdmin
  .storage.from("user-uploads")
  .createSignedUploadUrl(objectKey); // expires quickly; bound to this key

// Downloads use a short-lived signed read URL (private bucket, no public listing):
const { data: dl } = await supabaseAdmin
  .storage.from("user-uploads")
  .createSignedUrl(objectKey, 60); // 60s
```

A Supabase Storage RLS-style policy restricting the path prefix to the owner (see 28-supabase-rls):

```sql
-- GOOD: only allow a user to read/write objects under their own uid prefix
create policy "own-avatar-folder"
on storage.objects for all
to authenticated
using (
  bucket_id = 'user-uploads'
  and (storage.foldername(name))[1] = 'avatars'
  and (storage.foldername(name))[2] = auth.uid()::text
)
with check (
  bucket_id = 'user-uploads'
  and (storage.foldername(name))[1] = 'avatars'
  and (storage.foldername(name))[2] = auth.uid()::text
);
```

### Defense in Depth

- **Separate serving origin + tight headers.** Serve user content from a distinct cookieless host with `X-Content-Type-Options: nosniff`, a restrictive `Content-Security-Policy` (`sandbox; default-src 'none'`), and `Content-Disposition: attachment` for anything not explicitly safe to render. This contains an XSS/HTML/SVG upload to a useless origin (see 11-security-headers-csp).
- **Re-encode images** through a trusted processor (e.g., sharp) to strip polyglot payloads, embedded scripts, and EXIF; serve the re-encoded output, not the original bytes.
- **Antivirus / malware scanning.** Run ClamAV or a hosted scanner asynchronously; keep files in a quarantine prefix until they pass; never serve unscanned content. Treat AV as one layer, not the control.
- **Least-privilege storage.** The process writing uploads should not own application code or config; object-storage credentials should be write-scoped to the upload prefix only.
- **Resource caps everywhere.** Body-size limits at the edge/proxy, decompression ratio/size/entry-count caps for archives, and timeouts for processing.
- **Keep extraction tooling patched.** 7-Zip ≥ 25.01, current archive libraries — Zip-Slip CVEs ship regularly (CVE-2025-11002, CVE-2025-3445, CVE-2024-57728); pin and update.

### Detection & Monitoring

- **Log and alert on traversal signatures** in path/filename params: `..`, `%2e%2e`, `%252e`, null bytes, absolute-path prefixes. A WAF rule for these is cheap defense in depth.
- **Alert on extraction anomalies** — entries that resolve outside the target, symlink entries, or archives exceeding size/entry caps (each is an attempted Zip-Slip).
- **Track upload rejections** by reason (type/size/magic-byte mismatch) and AV hits; spikes indicate probing.
- **SAST** — flag `path.join`/`os.path.join`/`fs.readFile`/`fs.writeFile`/`open()` with input-derived paths, and archive-extraction calls without bound-checks (Semgrep/CodeQL rules exist for Zip-Slip).
- **Monitor the upload directory / bucket** for unexpected file types or files appearing outside the expected prefix.

## How to Apply

### Decision Checklist

1. Does any path I `read`/`write`/`include`/`fetch`, or any storage key, derive from user input? Then canonicalize and bound-check it against a fixed base before use.
2. Am I keeping the client's filename as a path? Replace it with a server-generated UUID/hash key; retain the original name only as display metadata.
3. Do I validate type by **magic bytes** and allow-list, not by extension or `Content-Type`?
4. Are per-file and aggregate **size limits** enforced before fully reading the body?
5. If I extract archives: do I bound each entry, refuse `..`/absolute/symlinks, and cap total size, entry count, and ratio?
6. Are uploads stored **outside any executable/web-root path** and served from a **separate cookieless origin** with `nosniff` + explicit content-type?
7. Do downloads/uploads use **short-lived signed URLs**, with storage RLS scoping objects to the owner's prefix?
8. Is content **AV-scanned** and (for images) **re-encoded** before it is served?
9. Is the extraction tooling/library patched against current Zip-Slip CVEs?

### Common Mistakes

1. **Saving the upload under its client-supplied name.** The single most common root cause of both traversal and CWE-434 RCE.
2. **Validating extension or `Content-Type` only.** Both are attacker-controlled; only the file body's magic bytes are meaningful — and even those don't make HTML/SVG safe to render same-origin.
3. **Blacklisting `../` with a single `replace`.** `....//` collapses back to `../`; encodings and Unicode bypass naive filters. Canonicalize and *verify the result*, don't sanitize-by-substitution.
4. **Trusting archive entry names** and writing to `join(dest, name)` — Zip-Slip. Bound-check every entry; refuse symlinks.
5. **Serving user files from the app's own origin** without `nosniff`/`attachment`, letting an SVG/HTML/polyglot run as your origin.
6. **Forgetting symlinks.** Path checks that don't `realpath`/resolve symlinks are bypassed by a symlinked entry or upload.
7. **No size/decompression caps**, enabling zip bombs and memory/disk DoS.
8. **Public buckets / guessable object keys** instead of private storage with signed URLs and per-owner RLS — enables cross-tenant read.
9. **Treating Workers/serverless as immune** because there is no disk — the same bug reappears as unbounded R2/S3 object keys.

### Integration with Other Topics

- **08-xss** — uploaded SVG/HTML and content-type sniffing are stored-XSS vectors; the separate-origin + `nosniff` defenses here are the upload-specific half of that story.
- **11-security-headers-csp** — `X-Content-Type-Options: nosniff`, `Content-Disposition`, and the sandboxed CSP for the user-content origin.
- **16-nextjs-middleware-authz** — authorize who may upload/download before any file logic runs; pair with signed URLs at the edge.
- **28-supabase-rls** — storage RLS policies that scope objects to `auth.uid()` prefixes (shown above) and gate signed-URL issuance.
- **34-owasp-api-top-10** (api-auth-security) — Zod-validate filenames, sizes, and content-type claims at the request boundary, matching the investing API's Zod-validated POST endpoints.
- **43-cloudflare-workers-pages-security** — R2/object-storage key scoping, signed URLs, and edge body-size limits on Cloudflare.
- **52-securing-vibecoded-checklist** — AI-generated upload handlers routinely save by client filename and trust `Content-Type`; audit them specifically against this checklist.

## Resources

### Essential Reading

- OWASP File Upload Cheat Sheet — https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html
- OWASP Input Validation Cheat Sheet — https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
- CWE-22: Improper Limitation of a Pathname to a Restricted Directory — https://cwe.mitre.org/data/definitions/22.html
- CWE-23: Relative Path Traversal — https://cwe.mitre.org/data/definitions/23.html
- CWE-434: Unrestricted Upload of File with Dangerous Type — https://cwe.mitre.org/data/definitions/434.html
- OWASP Top 10:2025 — https://owasp.org/Top10/2025/

### Online Resources

- Snyk Research: Zip-Slip vulnerability (write-up + affected ecosystems) — https://security.snyk.io/research/zip-slip-vulnerability
- 7-Zip CVE-2025-11002 advisory (Zip-Slip/symlink → RCE; fixed 25.00/25.01) — https://nvd.nist.gov/vuln/detail/CVE-2025-11002
- Supabase Storage — signed URLs & access control — https://supabase.com/docs/guides/storage/security/access-control
- Cloudflare R2 — presigned URLs — https://developers.cloudflare.com/r2/api/s3/presigned-urls/
- MDN: X-Content-Type-Options — https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Content-Type-Options
- `file-type` (magic-byte sniffing) — https://github.com/sindresorhus/file-type · ClamAV — https://www.clamav.net/

### Practice Exercises

1. **Traversal lab** — build a `?file=` download endpoint that joins input onto a base dir, exfiltrate `.env` with `../`, then fix it with the canonical bound-check pattern and confirm `....//` and `%2e%2e%2f` are both blocked.
2. **Zip-Slip a server** — craft an archive whose entry name is `../../<writable path>/pwned`, watch the naive extractor escape its target, then add the `safeJoin` + symlink/size caps and confirm extraction is contained.
3. **Magic-byte bypass** — upload a `.png` whose body is actually `<script>`/PHP, verify extension-only validation accepts it, then add `file-type` sniffing and confirm rejection.
4. **Same-origin SVG XSS** — serve an uploaded SVG with `<script>` from the app origin, trigger script execution, then move serving to a cookieless origin with `nosniff` + sandboxed CSP and confirm it no longer runs.
5. **Signed-URL pipeline** — replace a public bucket with private Supabase Storage: issue server-side signed upload/download URLs, add a per-owner-prefix RLS policy, and verify a user cannot read another user's object key.
