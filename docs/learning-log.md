# Learning Log

## Day 1

Answer in your own words. No copying from JOURNEY.md or AI.

1. Why does the code INSERT first and check afterwards, instead of checking first?

   Answer:

2. What is request_hash for, and why does payload_hash use sort_keys=True?

   Answer:

3. Why does POST return 202 and not 201?

   Answer:

4. Why are there two tables, Enquiry and ProcessingJob, instead of one?

   Answer:

5. Why is EnquiryInput (schema) a separate class from Enquiry (model)?

   Answer:

- Hours worked:
- What I can now explain that I could not this morning:
- What I predicted wrong, and why:
- What still confuses me:
- Commit link:

## Day 2

Answer in your own words. No copying from JOURNEY.md or AI.

1. Why does the service raise IdempotencyConflict instead of HTTPException?

   Answer:

2. Why does the transaction (session.begin) live in the service and not in the route?

   Answer:

3. Next week a background worker needs to read enquiries. Which file will it call, and why does it not need anything from api/?

   Answer:

4. A new rule: "reject enquiries from blocked email domains". Which file does it go in, and why?

   Answer:

5. A new setting: MAX_MESSAGE_LENGTH read from the environment. Which file holds the setting, and which file uses it?

   Answer:

- Hours worked:
- What still confuses me:
