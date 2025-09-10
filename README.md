# NutraMate Desktop Application

## How to Set Up the Development Environment

Install [Node.js](https://nodejs.org/en) and [Rust](https://www.rust-lang.org/tools/install).

Copy `.env.example` to `.env` and update the required environment variables.

```bash
# Linux/macOS
cp .env.example .env

# Windows
Copy-Item .env.example .env
```

Install the dependencies with:

```bash
npm install
```

Run the application in dev mode with:

```bash
npm run tauri dev
```

## How to Build the Application

For the detailed instructions, please refer to the [Tauri documentation](https://v2.tauri.app/plugin/updater/).

First, set up the development environment as described above.

Generate a public and private key with:

```bash
npm run tauri signer generate
```

Set environment variables for the password and generated private key with:

```bash
# Linux/macOS
export TAURI_SIGNING_PRIVATE_KEY="<private key>"
export TAURI_SIGNING_PRIVATE_KEY_PASSWORD="<The password you entered while creating the keys>"

# Windows
$env:TAURI_SIGNING_PRIVATE_KEY="<private key>"
$env:TAURI_SIGNING_PRIVATE_KEY_PASSWORD="<The password you entered while creating the keys>"
```

Go to `src-tauri/tauri.conf.json` and update the `plugins.updater.pubkey` field with the generated public key.

Then, build the application with:

```bash
npm run tauri build
```

After the build, you can find two files in `src-tauri/target/release/bundle/msi` directory.

* `NutraMate_{version}_{arch}_{language}.msi`
* `NutraMate_{version}_{arch}_{language}.msi.sig`

The `NutraMate_{version}_{arch}_{language}.msi` file is the final msi file that we can distribute to users. When you run the file, it will automatically install the application to their PC.

The `NutraMate_{version}_{arch}_{language}.msi.sig` file is a signature file that the updater server will include so that the application can verify the update is from a trusted source.

## How to Deliver the Updates to the Users

For the detailed instruction, please refer to the [Tauri documentation](https://v2.tauri.app/plugin/updater/).

In order to deliver the updates to the users, we need to set up a server that will host the update files. When the application starts, it checks for updates from the server by sending `GET` request to the url defined in the `src-tauri/tauri.conf.json` file. It's in `plugins/updater/endpoints` field. The endpoint should return a json with the following schema:

| Keys | Description
| --- | ---
| `version` | Must be a valid [SemVer](https://semver.org/), with or without a leading `v`, meaning that both `1.0.0` and `v1.0.0` are valid
| `notes` | Optional. Notes about the update.
| `pub_date` | Optional. The date must be formatted according to [RFC 3339](https://datatracker.ietf.org/doc/html/rfc3339) if present.
| `platforms` | Each platform key is in the `OS-ARCH` format, where `OS` is one of `linux`, `darwin` or `windows`, and `ARCH` is one of `x86_64`, `aarch64`, `i686` or `armv7`.
| `signature` | The content of the generated `.sig` file, which may change with each build. A path or URL does not work!
| `url` | The URL to download the installer file.

Example:

```json
{
  "version": "v0.1.1",
  "notes": "Testing a new update",
  "pub_date": "2000-01-01T00:00:00Z",
  "platforms": {
    "windows-x86_64": {
      "signature": "dW50cnVzdGVkIGNvbW1lbnQ6IHNpZ25hdHVyZSBmcm9tIHRhdXJpIHNlY3JldCBrZXkKUlVRTXRFYmJUNXJ4YUZSNHIvOE5GNUtRV3ZaRmFBUVNpM3pRNVk4NWwyc1gzVCt1dUFzN2NmTjVTYnpDVmU1a3Q3WGp5QU04MGhGVXBudncwYytNTENqS3J2aFhpNjg5Q0FJPQp0cnVzdGVkIGNvbW1lbnQ6IHRpbWVzdGFtcDoxNzUyODcxMDQ2CWZpbGU6TnV0cmFNYXRlXzAuMS4wX3g2NF9lbi1VUy5tc2kKYnVHOVN1ZGhSWUM2dXNTUitPVkptelBaRG9QR01sVVVsMzhBTWtpME15Ykk2TzRzaTBJMTYwKzVMQU5MQlB4MDdWMFFRcUE5aE85SWJUanRkYzc2QXc9PQo=",
      "url": "http://localhost:3000/update/NutraMate_0.1.1_x64_en-US.msi"
    }
  }
}
```

The server codebase for the application update is located at `src-server`.

When the server receives `GET` request to `https://<ip-address>/update/<file-name>`, it will serve the file located at `src-server/updates/<file-name>`. The application will send `GET` request to `https://<ip-address>/update/latest.json` to get the latest update information. NOTE: the endpoint is `update/` for the url, NOT `updates/`

Therefore, you can update the content of the `src-server/updates/latest.json` file to reflect the latest update information.

## Resources

### Desktop Tech Stack

* [Tauri](https://v2.tauri.app/) - For building cross-platform desktop apps with web technologies
* [TWAIN](https://github.com/twain/twain-specification) - The interface for accessing scanners.
* [Dynamic Web TWAIN](https://www.dynamsoft.com/web-twain/overview/) - A third-party solution for accessing scanners and scanning images easily
* [DynaRithmic TWAIN Library](https://dynarithmic.com/details_dtwain.html) - A library that provides a developer-friendly interface for integrating TWAIN scanners via FFI (Foreign Function Interface).
* [pdfium-render](https://crates.io/crates/pdfium-render) - Rust bindings for Pdfium

### Web Tech Stack

* [React](https://react.dev/) - For building user interfaces
* [TailwindCSS](https://tailwindcss.com/) - For styling the web components
* [Shadcn UI](https://ui.shadcn.com/) - A react component library
* [Lucide](https://lucide.dev/) - A react icon library
* [Zod](https://zod.dev/) - A library for validating JSON data from REST APIs and the file system.
* [Vite](https://vitejs.dev/) - A frontend build tool
* [Tanstack Router](https://tanstack.com/router/latest) - A routing library for React for building single-page applications
* [Zustand](https://zustand.docs.pmnd.rs/getting-started/introduction) - A state management library for React

### Downloads

* `TWAIN` -  [dsm_{numbers}.zip](https://github.com/twain/twain-dsm/releases). Inside the .zip file, `TWAINDSM.dll` is located at `dsm_{numbers}/windows/64` folder.
* `pdfium` - [pdfium-win-x64.tgz](https://github.com/bblanchon/pdfium-binaries/releases). Inside the .tgz file, `pdfium.dll` is located at `bin` folder.
* `DynaRithmic TWAIN Library` - [release_libraries.zip](https://github.com/dynarithmic/twain_library/blob/master/binaries/64bit/full_logging/release_libraries.zip). You also need [twaininfo.txt](https://github.com/dynarithmic/twain_library/blob/master/text_resources/twaininfo.txt). Inside the zip file, you can find `dtwain64u.dll` and `dtwain64u.lib`.
