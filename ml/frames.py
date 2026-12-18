"""Wording families. Within a family the last two frames are held out."""
FRAMES = {
    'deadline': [
        'Submit {c} {a} {n} by {d} before {t}.',
        '{d} is the last day for {a} #{n} in {c}. Cutoff {t}.',
        'For {c}, upload your {a} {n} on or before {d}, {t}.',
        'Portal closes at {t} on {d} for {c} {a} {n}.',
        '{a} {n} ({c}) must reach me no later than {t} on {d}.'],
    'incomplete': [
        'Finish {a} {n}. I will share the due date in class.',
        'Please complete {a} {n} by {d}.',
        '{c} students, bring {a} {n}. Details to follow.',
        'Still waiting for {a} {n} from everyone. Date to be announced.',
        'No date fixed yet for {c} {a} {n}. Please keep it ready.'],
    'session': [
        '{c} {l} on {d} from {s} to {e} in {v}. Batch {b}.',
        '{b} students assemble at {v} for {c} {l}.\n{d} | {s} - {e}',
        '{d}: {c} {l} for batch {b} at {v}, {s} till {e}.',
        'Reporting point for {b}: {v}. The {l} for {c} runs {s} to {e} on {d}.',
        'Block {s} to {e} on {d}, {b}. We have {c} {l} in {v}.'],
    'schedule': [
        '{c} schedule for {d}\n{l}\n{slots}\n{q}\n{tests}',
        'Attend both sessions on {d} for {c}.\nMorning {l}:\n{slots}\nAfternoon {q}:\n{tests}',
        '{d} | {c}\nPart I - {l}\n{slots}\nPart II - {q}\n{tests}',
        '{c} students please note the timings below for {d}.\nFirst {l}\n{slots}\nThen {q}\n{tests}',
        'Batch timetable ({d})\nSubject: {c}\n{l} slots\n{slots}\n{q} slots\n{tests}'],
    'alternative': [
        'For {c} {a} choose {d} at {s} or {d2} at {s2}.',
        'Come once for {a} ({c}). Either {d} {s} OR {d2} {s2}.',
        '{c} {a} slots: {d} {s} / {d2} {s2}. Pick one.',
        'Miss the {d} {s} slot? You can attend {c} {a} on {d2} at {s2} instead.',
        'One visit is enough for {a} in {c}. Available {s} on {d} or {s2} on {d2}.'],
    'change': [
        '{c} {a} {n} deadline extended from {d} to {d2}.',
        'Correction: {a} {n} for {c} is due {d2}, not {d}.',
        'Old date {d} stands withdrawn. Revised date {d2} for {c} {a} {n}.',
        'You now have until {d2} for {a} {n} ({c}). Earlier cutoff was {d}.',
        'Ignore the {d} deadline for {c} {a} {n}. New submission date is {d2}.'],
    'context': [
        '{c} {a} {n} marks have been uploaded on {d}.',
        'Attached are the solutions to {a} {n} for {c}, discussed on {d}.',
        'The {c} {a} {n} was completed on {d}. Thank you all.',
        'For reference only: results of {c} {a} {n} were published on {d}.',
        'No action needed. These are the statistics for {a} {n} in {c} from {d}.'],
    'paired': [
        'Submit both {a} {n} and {n2} for {c} by {d}.',
        '{c} finalization on {d}. Bring {a} {n} & {n2}.',
        'All students must finish {c} {a} numbers {n}, {n2} before {d}.',
        'Two submissions pending for {c}: {a} {n} plus {n2}. Last date {d}.',
        'Before leaving on {d}, hand in {a} {n} as well as {n2} for {c}.'],
    'registration': [
        '{f} on {d2} at {v}. Last date for {r}: {d} {t}.',
        '{r} closes {d} by {t}.\n{f} will be held at {v} on {d2}.',
        'Venue: {v}. {f} date: {d2}. Complete {r} by {t} on {d}.',
        'Planning to attend {f} at {v} on {d2}? Finish {r} before {d}, {t}.',
        'The {d2} programme at {v} is {f}. We stop accepting {r} at {t} on {d}.'],
    'mixed': [
        '{c} ka {a} {n} {d} tak submit kar dena.',
        'Sab log {d} ko {c} {a} {n} leke aana.',
        'Pls {a} {n} complete krlo, {c} ki last date {d} hai.',
        '{d} ke baad {c} ka {a} {n} accept nahi hoga.',
        'Reminder hai, {a} {n} jama karna hai {d} tak. Subject {c}.'],
}

# Roles reference slot names, never text matches. Shared headings can be reused.
LINKS = {
    'deadline': ['deadline c a n d t'],
    'incomplete': ['deadline c a n d'],
    'session': ['session c l b d s e v'],
    'schedule': ['session c l b d s e', 'session c l b2 d s2 e2',
                 'session c q b3 d s3 e3', 'session c q b4 d s4 e4'],
    'alternative': ['alternative c a d s', 'alternative c a d2 s2'],
    'change': ['context c a n d', 'change c a n d2'],
    'context': ['context c a n d'],
    'paired': ['deadline c a n d', 'deadline c a n2 d'],
    'registration': ['session f d2 v', 'deadline r d t'],
    'mixed': ['deadline c a n d'],
}
