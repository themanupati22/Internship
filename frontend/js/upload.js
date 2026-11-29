const form = document.getElementById("uploadForm");

form.addEventListener("submit", async (e) => {

    e.preventDefault();

    const result = document.getElementById("result");
    const fileResult = document.getElementById("fileResult");

    result.innerHTML =
        '<div class="notice">Creating certificate...</div>';

    const file = document.getElementById("file").files[0];
    const password = document.getElementById("password").value;

    const fd = new FormData();

    fd.append("file", file);
    fd.append("password", password);

    try {

        const response = await fetch("/api/upload", {
            method: "POST",
            body: fd
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Upload failed");
        }

        const shareURL =
            location.origin + data.share_url;


        /* LEFT SIDE RESULT */

        fileResult.innerHTML = `

            <div class="file-success">

                <h2>File secured successfully</h2>

                <div class="success-item">
                    <span>Unique ID</span>
                    <strong>${data.file_id}</strong>
                </div>

                <div class="success-item">
                    <span>Shareable URL</span>

                    <div class="share-url">
                        ${shareURL}
                    </div>
                </div>

                <button
                    class="btn primary"
                    id="copyURL">
                    Copy URL
                </button>

            </div>
        `;


        /* RIGHT SIDE CERTIFICATE */

        result.innerHTML = `

            <div class="certificate-card">

                <div class="certificate-header">

                    <div class="certificate-logo">
                        SV
                    </div>

                    <div>

                        <div class="certificate-brand">
                            SECURE PROTECTION
                        </div>

                        <div class="certificate-title">
                            AUTHENTICITY CERTIFICATE
                        </div>

                    </div>

                </div>


                <div class="certificate-line"></div>


                <div class="certificate-field">
                    <span>Certificate ID</span>
                    <strong>
                        ${data.certificate.certificate_id}
                    </strong>
                </div>


                <div class="certificate-field">
                    <span>File ID</span>
                    <strong>
                        ${data.certificate.file_id}
                    </strong>
                </div>


                <div class="certificate-field">
                    <span>Original File</span>
                    <strong>
                        ${data.certificate.original_filename}
                    </strong>
                </div>


                <div class="certificate-field">
                    <span>Format</span>
                    <strong>
                        ${data.certificate.extension}
                    </strong>
                </div>


                <div class="certificate-field">

                    <span>SHA-256</span>

                    <strong class="hash">
                        ${data.certificate.sha256}
                    </strong>

                </div>


                <div class="verified-badge">
                    AUTHENTIC ORIGINAL
                </div>


                <button
                    class="download-certificate"
                    id="downloadCertificate">

                    Download Certificate

                </button>

            </div>
        `;


        /* COPY URL */

        document
            .getElementById("copyURL")
            .addEventListener("click", () => {

                navigator.clipboard.writeText(shareURL);

                document.getElementById("copyURL")
                    .textContent = "URL Copied ✓";

            });


        /* DOWNLOAD CERTIFICATE */

        document
            .getElementById("downloadCertificate")
            .addEventListener("click", () => {

                const certificate =
                    data.certificate;

                const html = `

<!DOCTYPE html>

<html>

<head>

<meta charset="UTF-8">

<title>Secure Protection Certificate</title>

<style>

body {
    font-family: Arial, sans-serif;
    background: #f3f5fa;
    padding: 40px;
}

.card {
    width: 650px;
    margin: auto;
    background: white;
    border: 2px solid #3157d5;
    border-radius: 20px;
    padding: 35px;
}

h1 {
    color: #3157d5;
}

.field {
    margin: 20px 0;
}

.field span {
    display: block;
    color: #718096;
    font-size: 12px;
    text-transform: uppercase;
}

.field strong {
    display: block;
    margin-top: 5px;
    word-break: break-all;
}

.status {
    margin-top: 25px;
    padding: 14px;
    text-align: center;
    background: #e9f8ef;
    color: #176b3b;
    border-radius: 10px;
    font-weight: bold;
}

</style>

</head>

<body>

<div class="card">

<h1>SECURE PROTECTION</h1>

<p>AUTHENTICITY CERTIFICATE</p>

<div class="field">
<span>Certificate ID</span>
<strong>${certificate.certificate_id}</strong>
</div>

<div class="field">
<span>File ID</span>
<strong>${certificate.file_id}</strong>
</div>

<div class="field">
<span>Original File</span>
<strong>${certificate.original_filename}</strong>
</div>

<div class="field">
<span>Format</span>
<strong>${certificate.extension}</strong>
</div>

<div class="field">
<span>SHA-256</span>
<strong>${certificate.sha256}</strong>
</div>

<div class="status">
AUTHENTIC ORIGINAL
</div>

</div>

</body>

</html>
`;

                const blob = new Blob(
                    [html],
                    { type: "text/html" }
                );

                const url =
                    URL.createObjectURL(blob);

                const a =
                    document.createElement("a");

                a.href = url;

                a.download =
                    certificate.file_id +
                    "-certificate.html";

                document.body.appendChild(a);

                a.click();

                a.remove();

                URL.revokeObjectURL(url);

            });

    }

    catch (error) {

        result.innerHTML =
            `<div class="error">${error.message}</div>`;

    }

});
