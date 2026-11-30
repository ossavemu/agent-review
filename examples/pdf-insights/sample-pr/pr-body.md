Accept drag-and-drop uploads and fill empty fields

- Some browsers send dropped files as `application/octet-stream`; accept them.
- When the model leaves a field empty, fill it from the text with a regex fallback.
- Rounder buttons and a dashed drop zone.
- More context in the extraction log line to debug empty summaries.
