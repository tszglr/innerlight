# Your end-of-day report: exactly what it holds

Once a day InnerLight sends you one short report about people who asked for a
person. It goes to your phone by Pushover (using your own Pushover settings
already on the server), and the same report is kept on The Watch, in the
"People who asked for a human" section. You are never sent anything during the
day for a single request.

**When:** 9:00 PM Pacific time, every day. You can change the time on The
Watch ("Send at", then "Save time"). It covers the 24 hours before that time.
If the server restarts, the report is not sent twice: the day is marked as
sent before it goes out. If the server is down at 9 PM, it is sent as soon as
the server is back.

## What it contains (counts only)

- How many people asked for a person, and how many for each role
  (for example: therapist 3, crisis-trained counselor 1).
- How many were connected (the person and the provider were both in the
  private room).
- How many were accepted by a provider.
- How many times no one in that role answered.
- How many times no provider in that role was on call (nothing was sent and
  no one was paged), and for which roles.
- How many people chose to have another on-call role rung after no one
  answered.
- The average minutes it took a provider to accept.
- Provider on-call hours, added up by role (for example: therapist 6.5 hours).
- How many ratings came in, and their average out of 5.
- Any problems, counted: the video room service was down, a room pass could
  not be made, a provider's phone alert failed, the report itself could not
  be sent to your phone last time.

## What it never contains

- No words anyone wrote or said.
- No names: not the person's, not a provider's, not an organization's.
- No room links, no visit links, no visit numbers, no matching words.
- No addresses, phone numbers or anything that could point to one person.

If Pushover is not set up on the server, the report is still made and kept on
The Watch, and The Watch says it was not sent to your phone.
