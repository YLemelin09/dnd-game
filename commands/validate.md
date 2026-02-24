# Validate Command

Purpose: Run a full integrity and consistency audit of all campaign files without modifying story content or making automatic repairs.

See canon/validator.md for full implementation details and suggested repair commands.

When invoked, Validate will produce a structured report with ✅ Passed checks, ⚠️ Warnings, and ❌ Errors, and will suggest one or more of the optional repair commands (`Repair indexes`, `Reconcile current session`).
