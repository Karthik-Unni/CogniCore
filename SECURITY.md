# Security policy

CogniCore's current SDK/runtime foundation is under active development; the cinematic showcase is not production-ready. There is no supported long-term maintenance release line yet. Report issues against current main and include affected commits/versions when known.

## Report privately

Prefer [GitHub private vulnerability reporting](https://github.com/Karthik-Unni/CogniCore/security/advisories/new) when the repository offers **Report a vulnerability**. The authenticated repository API reported this feature **disabled at the assessment baseline**. It was not enabled by this infrastructure change. Until the maintainer enables it, or if the form is unavailable, email **[karthikunni2111@gmail.com](mailto:karthikunni2111@gmail.com)**.

**Do not disclose vulnerabilities, exploit instructions, credentials, sensitive simulation data or sensitive misconduct reports through public GitHub issues.** Conduct reports should follow [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

Include the affected component/version, impact, minimal reproduction in an environment you control, expected versus observed behavior and any suggested mitigation. Redact live tokens and personal/private data. Avoid testing against other people's worlds or services. Submit only the information necessary for confidential triage.

Reports will be handled confidentially and shared only as necessary to investigate and coordinate a response. We do not promise fixed response or resolution deadlines. Public advisories and remediation issues should be coordinated with the maintainer; public issue bodies must not contain sensitive attack details.

## Contributor requirements

Keep provider credentials on the server. Do not add arbitrary provider proxies, interpolate narrative content as HTML, or expose administrator/debug state to players. Preserve world/actor authorization and validated state restoration. Use established libraries for authentication; do not invent cryptographic schemes. Reject invalid input before mutation and test cross-world isolation. Keep CI read-only for untrusted contribution code and never make secrets available to fork PR execution.

Do not commit `.env` files, tokens, private keys, local databases or caches. Use deterministic, obviously fake test credentials. SQLite snapshots contain private character knowledge in plaintext and require protected storage and appropriate backups.

The legacy frontend remains unsuitable for public deployment. Do not reactivate Vercel, change production deployment settings, enable paid services or publish a production release without explicit maintainer approval. Known high-level release gates are in [ROADMAP.md](ROADMAP.md); private findings stay in private reporting channels.
