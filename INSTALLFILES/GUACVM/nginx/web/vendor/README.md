# Locally served Markdown dependencies

Exercises uses these reviewed browser builds without a runtime CDN dependency:

| File | Package | Download source | SHA256 |
|---|---|---|---|
| marked.umd.js | marked 18.4.0 | https://unpkg.com/marked@18.4.0/lib/marked.umd.js | ab94b9fb8f0be18b3f0e3e25982653014149e36edde6a16367e327f10e273bdc |
| purify.min.js | dompurify 3.5.1 | https://unpkg.com/dompurify@3.5.1/dist/purify.min.js | a13be6d8a4a810f42894a3112b219d642e403146100afee22d923a0ae9476d64 |

Retrieved 2026-12-07. Marked's MIT terms are in MARKED-LICENSE. DOMPurify's
upstream dual-license text is in DOMPURIFY-LICENSE; preserve these files and the
library headers. Sources: https://github.com/markedjs/marked and
https://github.com/cure53/DOMPurify. Source maps are not required at runtime.

Review security updates, replace exact versioned artifacts, update the checksums
in the test and run the real-browser XSS/navigation regression before merging.
Only content updates are dynamic; library/code updates require a GuacVM update.
