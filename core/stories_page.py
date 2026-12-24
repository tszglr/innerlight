"""How a visit goes (/stories), rebuilt from the ground up (Dec 24, 2026).

Toshay's words: "we need to make this page look differnt feel diffent and the
stories different and at leasdt 10 stories some funny engaging but showing
results ... start from the ground up" and "not just the stories the entire
section gets rebuilt from the ground up even the feel of the page and it must
be user freindly".

The whole page is built here and handed to _info_page in the main app, so the
site's header, language menu, 988 button and footer stay the same.

TO DROP A STORY: take its number out of SHOWN below. Nothing else changes.
The stories themselves are the one data list STORIES further down.

The page describes only the direct connection: the person picks the kind of
professional, sees and chooses their own words, InnerLight rings every
checked professional on call in that role, the first to accept joins them in
a private room with one-time passes, the video goes straight between the two
devices encrypted end to end, what they shared is sealed and deleted after 30
days, and nobody else is ever in between.
"""
import html as _html
import re as _re

# The stories that show on the page, in this order. Remove a number to drop it.
SHOWN = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13)

TALK_HREF = "/handoff/clinical"      # pick a counselor, therapist or psychiatric care
LEGAL_HREF = "/handoff/legal"        # pick an attorney
CALM_HREF = "/"                      # the calm visit (home)

LABEL = ("Every story here is an illustrative composition, built from the kinds of things "
         "people really face. None of them is a real person.")

# Part 2 of the draft, word for word: six lines, shown as six tiles.
# Each tile opens the page where that step happens.
PRIVACY_TITLE = "How we connect you, and keep it private"
PRIVACY = [
    ("You pick the kind of person you want: a crisis counselor, a therapist, a psychiatrist "
     "or psychiatric nurse practitioner, or an attorney.", TALK_HREF, "Choose a person"),
    ("You see your own words first and choose exactly what to share. Nothing goes without your yes.",
     TALK_HREF, "See this step"),
    ("We ring every checked professional of that kind who is on call. The first one to say yes joins you.",
     TALK_HREF, "See this step"),
    ("You meet in a private video room made for your visit alone, with a one-time pass for each of you. "
     "Nobody else is ever in between. Not our staff. Not the founder. No one.", TALK_HREF, "See this step"),
    ("Every professional is checked against federal and California lists and the State Bar before they "
     "can appear, and checked again every month.", "/join", "For professionals"),
    ("What you shared is sealed, and it is deleted after 30 days.", "/privacy", "Your privacy"),
]

# Filter chips: key, label. One color per need, so a visitor learns the colors.
NEEDS = [
    ("panic", "Feeling panic"),
    ("therapy", "Therapy"),
    ("meds", "Medication"),
    ("money", "Housing and money"),
    ("family", "Family and legal"),
    ("grief", "Grief"),
    ("smile", "Make me smile"),
]
NEED_LABEL = dict(NEEDS)
# fill (vivid), text on the day paper, text on the evening panel
COLORS = {
    "panic":   ("#FF6B5B", "#C2362A", "#FF8A7D"),   # coral
    "therapy": ("#9B82FF", "#5B3CC4", "#A994FF"),   # violet
    "meds":    ("#38B6FF", "#0B6BAF", "#7DD3FC"),   # sky blue
    "money":   ("#FFC93C", "#14231F", "#FFD866"),   # sunflower yellow
    "family":  ("#14B8A6", "#0F766E", "#2DD4BF"),   # teal
    "grief":   ("#5B8CFF", "#2F55C8", "#9DB8FF"),   # periwinkle blue
    "smile":   ("#FFC93C", "#14231F", "#FFD866"),
}
RESULT_FILL = "#3DBE5A"   # leaf green: every Result badge, so "green = what changed"

# ---------------------------------------------------------------------------
# THE STORIES (from stories_draft.md, Part 4, text exactly as written).
# tags: the needs a story shows under (the first one sets its color).
# badge: the short words on the tile's Result badge (suggested wording, taken
# from that story's own Result line, for Toshay's approval).
# ---------------------------------------------------------------------------
STORIES = [
    dict(
        n=1,
        title='Twelve Minutes in the Supply Closet',
        who='Lead data architect, 38',
        need='panic at work',
        pro='crisis-trained counselor',
        when='Tuesday, 10:15 a.m.',
        tags=('panic', 'smile'),
        badge='Kept her job',  # suggested wording, from its Result
        hook='The quarterly review starts at 10:30.',
        before="Hiding among the toner, sure she'd lose everything",
        after='Gave the update at 10:31, started therapy two weeks later.',
        paras=[
            'The quarterly review starts at 10:30. Simone Garrett, lead data architect, eleven years at the company, the person everybody calls when the system goes down, is sitting on a box of printer paper in the third-floor supply closet. She cannot feel her hands.',
            'Her heart is pounding like a marching band. One voice in her head is very sure she is dying. Another voice is very sure everyone is about to find out.',
            "She opens InnerLight because it is the only thing on her phone that isn't email. Tall grass moves on the screen, one of the founder's own photos, and the sound of ocean waves starts. She turns it down fast. The closet echoes, and the last thing she needs is Greg from Finance hearing the Pacific Ocean behind a door marked TONER.",
            'She types: "panic attack. presentation in 15 min. hiding in a closet like a raccoon."',
            "The companion gives her own words back to her: *Your body is in full alarm, you have fifteen minutes, and you found the one quiet room on the floor. That isn't a raccoon. That's a plan.*",
            'She laughs once, a surprised, shaky laugh. Then she taps **I want a person** and picks **crisis-trained counselor**. Her words appear on the screen. She deletes the raccoon line (dignity), keeps the rest, and shares it.',
            'InnerLight rings every checked crisis counselor who is on call right now. Forty seconds later a face appears. "Simone? I\'m Priya. I\'m a crisis counselor. It\'s just you and me in this room, and I\'ve read what you wrote. Can you put both feet flat on the floor for me?"',
            'For ten minutes Priya walks her through it. Breathe out longer than you breathe in. Name five things you can see. ("Toner. Toner. More toner. A broken chair. A very sad plant somebody exiled in here.") Panic rises, peaks and passes, Priya tells her; it is loud, but it is not a heart attack, and it does not get to make her decisions.',
            'At 10:27 Simone\'s hands are her own again. Priya says, "You don\'t have to be perfect in there. You only have to be there."',
        ],
        result='Simone walked into the review at 10:31, one minute late, which no one noticed because Greg was later. She gave her update. Before the room closed, Priya helped her write down two therapist searches to try; two weeks later Simone started seeing a therapist on Thursdays, and the panic attacks have come less and less. She kept her job, her title and her nerve. She also rescued the plant.',
    ),
    dict(
        n=2,
        title='The Text That Said "Don\'t Freak Out"',
        who='Father, 44, transit supervisor',
        need='his 15-year-old',
        pro='crisis-trained counselor',
        when='Thursday, 4:40 p.m.',
        tags=('panic', 'family'),
        badge='Therapist the next week',  # suggested wording, from its Result
        hook='The text came in while Andre Coleman was signing off on the afternoon bus schedules.',
        before="A text he didn't know how to answer",
        after='A pediatrician visit the next morning and a therapist the next week.',
        paras=[
            'The text came in while Andre Coleman was signing off on the afternoon bus schedules.',
            "**Jaylen:** don't freak out\n**Jaylen:** i just don't want to be here anymore",
            "Andre read it standing up. Then sitting down. His supervisor's office suddenly felt like it had no air. He typed *what do you mean*, deleted it, typed *I'm coming home*, deleted that too. Every answer he could think of sounded like yelling, or like a lecture, or like the wrong thing.",
            'His sister had mentioned InnerLight months ago. He found it with shaking thumbs.',
            'He didn\'t look at the photos. He wrote fast: "my son just texted me he doesn\'t want to be here. I don\'t know what to say back. I don\'t want to make it worse."',
            "The companion didn't panic with him. *Your son reached out to you. That took trust. You want to answer in a way that keeps him talking.* Then: *Would you like to talk with a crisis counselor right now?*",
            'Yes. He picked **crisis-trained counselor**, checked his words, left every one of them in, and shared them.',
            'InnerLight rang every checked counselor on call. Under a minute later: "Andre, I\'m Lorraine. I\'m a crisis counselor. I\'ve read what you wrote. First thing: your son told you. That\'s a very good sign. Let\'s answer him together."',
            "Lorraine helped him write three plain sentences: *I'm really glad you told me. I'm not mad. I'm coming home now and I want to hear everything.* She told him it is safe, and helpful, to ask his son directly whether he's thinking about suicide, and to stay with him. She helped him plan what to do if the answer was yes, and which numbers to have ready. She stayed on while he walked to his car.",
            'At home, Jaylen was on his bed with his hoodie up. Andre sat on the floor and asked, the way Lorraine had said. They talked for two hours. Jaylen cried. Andre cried. Neither of them pretended it was fine.',
        ],
        result='The next morning Andre took Jaylen to his pediatrician, who connected them with a teen therapist; Jaylen started the following week. Three Saturdays later Andre attempted pancakes. They were terrible. Jaylen laughed so hard at them he had to sit down, the first real laugh his father had heard from him in months. Andre is keeping that sound.',
    ),
    dict(
        n=3,
        title='Forty-Two Hats',
        who='Grandmother, 71, speaks Spanish',
        need='grief',
        pro='therapist',
        when='Saturday, 6:05 a.m.',
        tags=('grief', 'therapy'),
        badge='Weekly grief therapy',  # suggested wording, from its Result
        hook="Señora Rosa Delgado's husband, Ernesto, owned forty-two hats.",
        before='Four months of a closed closet door',
        after='Weekly sessions, the hats given away, one kept.',
        paras=[
            "Señora Rosa Delgado's husband, Ernesto, owned forty-two hats. She knows because she counted them, at six o'clock on a Saturday morning, four months after the funeral, standing in front of the closet she had not been able to open since.",
            'Fedoras. Fishing hats. A cowboy hat he wore exactly once, to a quinceañera, where he danced so badly the band stopped to applaud. A knit cap with a pom-pom she had begged him, for thirty years, to throw away.',
            'She sat down on the bed holding the pom-pom hat and could not breathe for crying.',
            'Her grandson Mateo, 17, staying the weekend, found her there. He did not know what to say. He knew how to find things on a phone. He opened InnerLight and switched it to **Español**, and handed it to her.',
            'The companion wrote to her in Spanish, slowly, in her own words: *You opened his closet today. That is a very big thing to do alone at six in the morning.* She typed back for twenty minutes. About the hats. About the hospital. About how the house was too quiet, and how she still made two cups of coffee.',
            'When the companion asked if she would like to speak with a therapist, she said yes, and Mateo helped her pick **therapist**. She read her words, took out the part about the hospital bill ("that is not for a stranger"), and shared the rest.',
            "InnerLight rang every checked therapist on call. A therapist named Dr. Hannah Lindqvist accepted. She spoke English; Mateo sat close and put his grandmother's words into English and the doctor's into Spanish, very seriously, the way he never did at school.",
            'Dr. Lindqvist did not try to fix her grief. She asked about Ernesto. She asked about the cowboy hat. Rosa told the quinceañera story, and Mateo translated it so well that the doctor laughed out loud, and then Rosa laughed, and then she was crying again, but differently.',
        ],
        result="Rosa now sees a grief therapist every week, one who speaks Spanish, whom Dr. Lindqvist helped her find. In March she and Mateo gave forty-one hats to the men's shelter on First Street. She kept the pom-pom one. She wears it to water the garden.",
    ),
    dict(
        n=4,
        title='Three Hours Before the Chemistry Final',
        who='University student, 20, from Ukraine',
        need='panic and homesickness',
        pro='therapist',
        when='Wednesday, 1:20 a.m.',
        tags=('therapy', 'panic'),
        badge='Passed the final',  # suggested wording, from its Result
        hook="Oksana's English is excellent.",
        before='Thoughts racing in two languages',
        after='Slept five hours, passed the final, started campus counseling.',
        paras=[
            "Oksana's English is excellent. She thinks in English, jokes in English, writes lab reports in English. But at 1:20 a.m., three hours into not sleeping before her organic chemistry final, with her mother's last voice message playing over and over, her thoughts have gone back to Ukrainian, and they will not slow down.",
            'Her roommate is asleep. Her family is ten time zones away. She opens InnerLight, sees the language button, and picks **Українська**.',
            'For the first time in weeks, something answers her in her own language. *You are far from home, you are exhausted, and your mind will not let you rest.* She types for half an hour: about the news from home, about the exam, about feeling like she has to be perfect because her family gave up so much for her to be here.',
            'She picks a nature sound. Rain. It sounds a little like Kyiv in April.',
            'When the companion asks if she would like to speak with someone, she hesitates. Then she picks **therapist**. On the share screen she switches her words into English herself, line by line, careful and proud, and shares them.',
            'InnerLight rings every checked therapist on call. A therapist named Marisol Ferreira accepts.',
            '"Oksana, hi. I\'m Marisol. I read what you wrote, and your English is better than mine at one in the morning."',
            'Oksana laughs, which surprises her.',
            "They talk for forty minutes. Marisol does not tell her the war is fine, or that the exam doesn't matter. She helps her separate the two: what she cannot control tonight, and what she can. She teaches her a grounding exercise she can do at her desk during the exam. She helps her plan one message to her mother for the morning, so the worry has somewhere to go.",
            'Before the room closes, Oksana taps **save my place** and keeps the return code, just in case.',
        ],
        result='Oksana slept five hours. She took the final, used the grounding exercise twice, and passed with a B-plus. The next week she walked into her campus counseling center and booked a regular appointment. She never needed the return code, but she still has it, folded inside her phone case like a lucky coin.',
    ),
    dict(
        n=5,
        title='He Practiced the Speech on the Dog',
        who='Warehouse operations supervisor, 41',
        need='criminal record worry',
        pro='criminal defense attorney',
        when='Friday, 2:10 p.m.',
        tags=('family', 'smile'),
        badge='Started the new job',  # suggested wording, from its Result
        hook='Terrence Moody had been practicing his speech on the dog for three days.',
        before='A dream job offer and an old conviction',
        after='Dismissal petition filed, offer kept.',
        paras=[
            'Terrence Moody had been practicing his speech on the dog for three days.',
            '"I was nineteen," he told Biscuit, who was a very good listener and also asleep. "It was one mistake. I\'ve changed. I have a daughter. I coach her soccer team. I have been a supervisor for six years."',
            'The job was everything he had worked for: operations manager, a real salary, benefits for his daughter. The offer letter said *contingent on background check*. The background check was Monday.',
            'On Friday afternoon, on his break, he stopped talking to Biscuit and opened InnerLight.',
            "The companion let him get it all out. Then it gave the heart of it back to him: *You have built a life far bigger than one day when you were nineteen, and you're afraid that one day will be all they see.* It asked if he wanted to talk to a person. He picked **attorney**, then **criminal defense**. He read his words, added the year of the conviction and the county, and shared them.",
            'InnerLight rang every checked criminal defense attorney on call, each one already checked against the State Bar. Attorney Gabriel Mensah accepted.',
            '"Terrence, I\'ve read your note. Before anything else: you may have more options than you think, and some of them may already be working for you."',
            'For thirty-five minutes, Mr. Mensah asked careful questions. The charge. The sentence. Whether probation was finished (it was, seventeen years ago). He explained, in plain words, that California lets many people ask the court to dismiss an old conviction, and that newer California rules may already clear some old records on their own. He explained what employers in California are and are not allowed to ask about, and when. He told him exactly what to say if the employer asked on Monday, and it was much shorter than the speech.',
        ],
        result='Mr. Mensah took Terrence on as a client and filed a petition to dismiss the old conviction the following week. On Monday, Terrence told the employer the truth in two calm sentences, and named his attorney. He started as operations manager three weeks later. Biscuit was not told the new speech. Biscuit did not need it.',
    ),
    dict(
        n=6,
        title='The Pill That Ran on the Wrong Clock',
        who='Software tester, 33, uses a wheelchair',
        need='medication question',
        pro='psychiatric nurse practitioner',
        when='Monday, 9:00 p.m.',
        tags=('meds', 'smile'),
        badge='Asleep by eleven',  # suggested wording, from its Result
        hook='Leon Abernathy has used a wheelchair since a car accident at nineteen.',
        before='Twelve nights of no sleep and a fear of quitting',
        after='Asleep by 11 within a week, medicine kept.',
        paras=[
            'Leon Abernathy has used a wheelchair since a car accident at nineteen. He has a dry sense of humor about almost everything, including the twelve nights in a row he has spent staring at his ceiling since his new depression medicine started.',
            '"At this point," he types into InnerLight, "my ceiling and I are in a committed relationship."',
            "The companion takes him seriously and keeps his joke: *You've been awake for twelve nights, you're worn down, and the ceiling is the only one keeping you company.* Then he tells it the real thing: he is thinking about stopping the medicine, because the tiredness is making everything worse, but his depression is finally lifting and he is scared to lose that.",
            "The companion does not give medical advice. It asks whether he would like a psychiatric professional. He picks **psychiatrist or psychiatric nurse practitioner**. On the share screen he adds the medicine's name and dose and the time he takes it. He shares it.",
            "InnerLight rings every checked psychiatrist and psychiatric nurse practitioner on call. Each one has been checked against the national provider registry, the federal exclusion list and California's Medi-Cal suspended list. A psychiatric nurse practitioner named Imani Okonjo accepts.",
            'The room opens. "Leon, I\'m Imani. Thank you for not stopping your medicine on your own. I see you\'re taking it at nine at night."',
            '"Every night, right before bed. Like a responsible adult."',
            '"For a lot of people, this kind of medicine is energizing. Taken at bedtime, it can be like drinking coffee before you lie down."',
            'Leon stares at the screen. "So I\'ve been… caffeinating my ceiling."',
            'They both laugh. Then Imani is serious and careful. She asks about his other medicines, his sleep, his mood, any thoughts of harming himself (no). She explains that a change in timing is something to confirm with the doctor who prescribed it, and she helps him write a short, clear note to send first thing in the morning.',
        ],
        result="Leon's prescriber agreed the next day and moved the medicine to the morning. By the fifth night he was asleep by eleven. He kept the medicine, and he kept the progress it was giving him. He and his ceiling have since agreed to see other people.",
    ),
    dict(
        n=7,
        title='Lunch Break, Court Papers',
        who='Bakery shift lead and mother of twins, 36, born in Ethiopia',
        need='housing (eviction papers)',
        pro='tenant attorney',
        when='Wednesday, 12:30 p.m.',
        tags=('money', 'family'),
        badge='Case dismissed',  # suggested wording, from its Result
        hook='Selamawit Tesfaye gets thirty minutes for lunch.',
        before="A court summons and a deadline she didn't understand",
        after='Answer filed on time, repairs made, still in her home.',
        paras=[
            'Selamawit Tesfaye gets thirty minutes for lunch. On Wednesday she spent the first ten in her car reading court papers her neighbor had handed her that morning: **Summons. Unlawful Detainer.** Below that, a deadline counted in something called "court days."',
            'She has two eight-year-old twins, a lease, and a bathroom ceiling that has been leaking for four months. She asked the landlord to fix it three times. Then she stopped paying the part of the rent she was told she could hold back, and now there were court papers.',
            'She opened InnerLight in the parking lot.',
            "The companion let her be angry first. Then: *You've been asking for a repair for months, and now you're the one being taken to court. You need to know what to do before your lunch is over.* It asked if she wanted an attorney. She picked **attorney**, then **housing / tenant**. She typed out what mattered: the date she was handed the papers, the three repair requests, the months of the leak. She shared it.",
            'InnerLight rang every checked tenant attorney on call, each one checked against the State Bar. Attorney Rebecca Haddad accepted, eating a sandwich of her own.',
            '"Selamawit, I\'m Rebecca. We\'re both on lunch. Let\'s be fast and right. Do you have those three repair requests in writing?"',
            'She did. Texts, with dates.',
            'Rebecca counted the court days out loud with her, and showed her she had less time than she thought, but enough. She explained that a tenant has to file a written answer by the deadline or risk losing automatically, and that the leak and the written requests might be a real defense. She told her which free legal aid office could file with her that same week, and gave her the exact words to say when she called.',
        ],
        result="Selamawit's answer was filed two days before the deadline, with the repair texts attached. At the first hearing, the landlord's side agreed to settle: the ceiling was fixed, part of the held-back rent was forgiven, and the case was dismissed. The twins still live in their room. The ceiling no longer drips. Selamawit framed nothing, but she saved the texts forever.",
    ),
    dict(
        n=8,
        title='The Volcano and the Moving Truck',
        who='Father of two, 39, high school chemistry teacher',
        need='family law (custody)',
        pro='family law attorney',
        when='Sunday, 3:15 p.m.',
        tags=('family', 'smile'),
        badge='Shared schedule kept',  # suggested wording, from its Result
        hook="There is baking soda on every surface of Kwame Asante's kitchen.",
        before='A text saying the kids move out of state next week',
        after='Court request filed Monday, parenting plan kept.',
        paras=[
            "There is baking soda on every surface of Kwame Asante's kitchen. His daughter's science fair volcano is due Tuesday. It has erupted four times. Once onto the dog.",
            'At 3:15 on Sunday, mid-eruption, his phone buzzed. His ex-wife: *Just letting you know the kids and I are moving to Phoenix next Saturday. Job thing. We can work out visits.*',
            'Kwame has the kids every other week, by a court order they both signed. He read the text three times while red foam ran off the counter.',
            "He went out to the porch, so his kids wouldn't see his face, and opened InnerLight.",
            'He wrote fast and angry: about the order, about the six years of school pickups, about how "we can work out visits" meant four times a year. The companion did not take sides. It gave him back what mattered: *You have a court order, you\'ve been a steady father for six years, and you have six days.* It asked if he wanted an attorney. **Attorney → family law.** He reread his words, took out two things he\'d said about his ex in anger ("not helpful, not who I want to be"), and shared the rest.',
            'InnerLight rang every checked family law attorney on call. Attorney Sunita Rao accepted.',
            '"Kwame, I\'m Sunita. I\'ve read it. Breathe. Don\'t answer that text yet. Tell me what the order says about moving."',
            "She walked him through it in plain words: a parent with shared custody under a court order generally can't move the children far away without either the other parent's agreement or the court's permission, and there are emergency requests for exactly this kind of week. She told him what to save (the text, the order, his calendar of pickups), what to write back (one calm line), and what to do Monday morning.",
            'At the end, she asked what all the foam behind him was.',
            '"Science fair."',
            '"Does it work?"',
            '"Too well."',
        ],
        result="Sunita filed an emergency request with the family court on Monday morning. The move was paused until a hearing, where the court kept the shared schedule in place. The kids are still in Kwame's school district. The volcano took second place. The dog has forgiven him.",
    ),
    dict(
        n=9,
        title='Grandma Offered the Debt Collector Lemon Cake',
        who='Caregiver, 52, for her mother with dementia',
        need='medical debt',
        pro='consumer attorney',
        when='Tuesday, 7:30 p.m.',
        tags=('money', 'family', 'smile'),
        badge='Bill dropped to zero',  # suggested wording, from its Result
        hook='Debra Kowalczyk takes care of her mother, Irene, who has dementia and is very charming about it.',
        before='Collector calls six times a day',
        after='Calls stopped in a week, the bill cleared by charity care.',
        paras=[
            'Debra Kowalczyk takes care of her mother, Irene, who has dementia and is very charming about it.',
            'For three weeks a debt collector has been calling the house about a hospital bill from Irene\'s fall last spring. Six calls a day. Sometimes eight. Irene answers most of them. She has told the collector about her late husband, her prize roses and, twice, her lemon cake recipe, which she insists must use two whole lemons, "not one, I\'m not a monster."',
            "It would be funny if Debra weren't so tired, and so scared. The bill is $11,400. She has $600 in savings.",
            'On Tuesday evening, with Irene asleep in her chair, Debra opened InnerLight.',
            "She let it all out: the bill, the calls, the job she'd cut to part-time, the feeling that she was failing at everything at once. The companion answered gently: *You're carrying your mother, a job and a bill that feels impossible, and the phone won't stop.* It asked if she'd like to talk to a professional. **Attorney → consumer / debt.** She shared her words, plus the hospital name and the date of the fall.",
            'InnerLight rang every checked consumer attorney on call. Attorney Oyelaran Baptiste accepted.',
            '"Debra, I\'ve read it. First: you are allowed to make the calls stop. Let\'s do that tonight."',
            'Mr. Baptiste explained that a collector has to stop calling once you tell them in writing to stop, and that you can demand they prove the debt is real and correct. Then he asked a question nobody had asked her: "Did the hospital ever check whether your mother qualified for their financial help program?" California hospitals have to offer one, he said, and a lot of people who qualify are never told.',
            "They hadn't checked.",
            "He helped her draft two letters, right there in the room: one to the collector, one to the hospital's billing office.",
        ],
        result='The calls stopped within a week. A month later the hospital approved Irene for its financial help program, and the $11,400 bill dropped to zero. Debra sent Mr. Baptiste a thank-you note. Irene insisted on including the lemon cake recipe. Two whole lemons.',
    ),
    dict(
        n=10,
        title='The Parking Lot After the Holiday Dinner',
        who='Pharmacy student, 22, gay',
        need='coming out, crisis',
        pro='crisis-trained counselor',
        when='Thursday, 11:05 p.m.',
        tags=('panic', 'family'),
        badge='Safe that night',  # suggested wording, from its Result
        hook='Diego Fuentes-Park told his family he was gay between the turkey and the pie.',
        before='Alone in his car after a family dinner went wrong',
        after="A friend's couch that night, a therapist that month, a message from his mother.",
        paras=[
            'Diego Fuentes-Park told his family he was gay between the turkey and the pie.',
            'He had planned it for a year. He had a script. He did not plan for his father to put down his fork and leave the table without a word, or for his aunt to start praying out loud, or for his mother to just stare at her plate.',
            'Now it is 11:05 p.m. and he is sitting in his car in a grocery store parking lot with the engine off, still holding a foil-wrapped plate of pie his grandmother pressed into his hands on the way out. His grandmother, at least, had squeezed his arm.',
            'He opens InnerLight and types: "I came out tonight and it went so bad. I don\'t know where to go. I feel like I don\'t want to be anywhere."',
            "The companion slows down with him. *You told your family something true about yourself, and the room went cold. You're alone in your car, and it feels like there's nowhere to go.* Then it asks if he'd like a crisis counselor with him right now.",
            'He picks **crisis-trained counselor**, reads his words, shares all of them.',
            'InnerLight rings every checked counselor on call. In about a minute: "Diego, I\'m Joaquín. I\'m a crisis counselor, and it\'s just the two of us here. I read what you wrote. I\'m really glad you reached out tonight. Can I ask you something directly?"',
            "Joaquín asks him plainly whether he's thinking about suicide. Diego says he isn't sure, that he just feels like he's disappeared. Joaquín doesn't flinch and doesn't rush. He stays. He helps Diego name one person who would answer the phone tonight (his lab partner, Wren). He stays on while Diego calls her. He helps him plan the drive. He tells him, in a voice that clearly means it, that a lot of families who start out cold come around, and that Diego deserves people who are glad he exists while he waits.",
            '"Also," Joaquín says, "you are holding the pie like it\'s a baby."',
            '"My grandma made it."',
            '"Then your grandma\'s on your side."',
        ],
        result="Diego spent that night on Wren's couch. They ate the pie at 1 a.m. with two forks. That month he started with a therapist who works with LGBTQ young adults. Nine days after the dinner, his mother sent a long text that ended: *I don't understand everything yet. I love you. Come home for dinner Sunday.* He went.",
    ),
    dict(
        n=11,
        title='"I WOULD LIKE TO SPEAK TO A HUMAN"',
        who='Retired cardiologist, 78, widower',
        need='loneliness and low mood',
        pro='therapist',
        when='Monday, 8:10 a.m.',
        tags=('therapy', 'grief', 'smile'),
        badge='Weekly therapy, Tuesday chess',  # suggested wording, from its Result
        hook='Dr. Ellis Washington practiced cardiology for forty-one years.',
        before='A man who distrusted every app',
        after='Weekly therapy, Tuesday chess, Thanksgiving with his son.',
        paras=[
            'Dr. Ellis Washington practiced cardiology for forty-one years. He was one of the first Black cardiologists on staff at his hospital. He has opinions about technology, and he types them in capital letters.',
            'His granddaughter put InnerLight on his tablet. He opened it at 8:10 on a Monday morning, mostly to prove a point.',
            '"I DO NOT WISH TO CONFIDE IN A MACHINE," he typed. "I WOULD LIKE TO SPEAK TO A HUMAN."',
            "The companion did not argue. *You'd like a real person, not a machine. You can choose one right now.* It showed him the choices.",
            "He was, honestly, a little disappointed it hadn't put up a fight.",
            "He sat for a minute looking at the founder's photo on the welcome screen: trees against a moving sky. He noticed he'd been holding his breath. Then he typed, in lower case this time, what he had not told his son, or his granddaughter, or anyone: that since his wife, Evelyn, died two years ago, the days have no shape. He eats standing up. He has not been out of the house for anything but groceries since August.",
            'He picked **therapist**. On the share screen he read his own words and, to his surprise, left them all in.',
            'InnerLight rang every checked therapist on call. A therapist named Dr. Farida Haidari accepted.',
            '"Dr. Washington? I\'m Farida. You asked for a human. Here I am."',
            '"So I see. You\'re younger than my reading glasses."',
            '"Most people are," she said, and he laughed, the first time in a while.',
            'They talked for fifty minutes. She did not treat him like a fragile old man or like a patient. She asked about his work, about Evelyn, about what a good day used to look like. Together they built a small plan with one real thing in it every day: a walk, a phone call, a meal sitting down.',
        ],
        result="Dr. Washington now sees Dr. Haidari every week. In January he joined the Tuesday chess group at the community center, where he is feared. He called his son and invited himself to Thanksgiving, and his son cried on the phone. He still types in capital letters, but only when he's winning.",
    ),
    dict(
        n=12,
        title='The Anniversary Nobody Else Remembers',
        who='Army veteran, 45, now a civil engineering inspector',
        need='anniversary of losing a friend',
        pro='crisis-trained counselor',
        when='Friday, 12:00 noon',
        tags=('grief', 'panic'),
        badge='Kept his VA appointment',  # suggested wording, from its Result
        hook='Every year on the same date in March, Ramon Bautista loses a whole day.',
        before='Sitting in his truck instead of eating lunch',
        after='A call to his old squad, his VA appointment kept.',
        paras=[
            "Every year on the same date in March, Ramon Bautista loses a whole day. He doesn't tell anyone. His coworkers just know he gets quiet in March.",
            'This year it\'s a Friday. At noon he\'s in his truck outside a construction site, inspection clipboard on the dashboard, not eating his lunch. Fourteen years ago today, his friend Sergeant Tomás "Tito" Ruiz died in Afghanistan. Ramon was forty feet away.',
            'He opens InnerLight. He doesn\'t type much. "today\'s the day. 14 yrs. can\'t shake it."',
            "The companion meets him there: *Today is the day you lost him. Fourteen years, and it still lands like it was yesterday.* He writes a little more. About Tito's terrible jokes. About the guilt that sits in his chest every March like a stone.",
            "The companion asks if he'd like to talk with someone right now. He picks **crisis-trained counselor**. He shares his words.",
            'InnerLight rings every checked counselor on call. A counselor named Bernadette Kwarteng accepts.',
            '"Ramon, I\'m Bernadette. I\'ve read what you wrote about Tito. I\'m sorry. I\'m here as long as your lunch lasts, or longer."',
            "She doesn't rush to make it better. She asks about Tito. Ramon tells her about the time Tito convinced a whole platoon that the base was getting a water park. He laughs, then he goes quiet. Bernadette asks how he's been sleeping, whether he has support, whether he's ever thought about hurting himself (not now, he says, but some Marches were bad). She helps him with what he can do today: call one person who knew Tito. Keep his VA appointment on Tuesday, the one he was going to cancel.",
            "He has to go back to work before they're done. He taps **save my place** and gets a return code, so he can come back tonight without starting over.",
        ],
        result='That afternoon Ramon called Danny, who was in the squad with them. Danny picked up on the first ring and said, "I know what day it is, man." They talked for an hour about Tito\'s water park. Ramon kept his VA appointment on Tuesday and has kept every one since. He didn\'t need the return code that night. He knows it\'s there.',
    ),
    dict(
        n=13,
        title='A Lullaby in the Key of 3 p.m.',
        who='Civil engineer on maternity leave, 31',
        need='new-mother anxiety',
        pro='therapist',
        when='Tuesday, 3:00 p.m.',
        tags=('therapy', 'panic'),
        badge='Started weekly sessions',  # suggested wording, from its Result
        hook='Amara Nwosu designs bridges.',
        before="Racing thoughts during the baby's nap",
        after='A perinatal therapist, a plan with her doctor, a song her daughter now asks for.',
        paras=[
            'Amara Nwosu designs bridges. She has calculated wind loads on structures longer than a football field. She cannot, at 3:00 on a Tuesday, seven weeks after giving birth, make her brain stop checking whether her sleeping baby is still breathing.',
            'She has checked eleven times in forty minutes. Her daughter, Zuri, is fine. Zuri is snoring, a tiny, outrageous snore for someone who weighs eleven pounds.',
            "Amara sits on the nursery floor and opens InnerLight. She doesn't want to talk yet, so she does something else. She opens the music tool, Zenisys, and starts building a song. A soft drum. Three notes. Then a melody she hums into her head, the one her own mother used to sing in Igbo. The buttons are plain and easy. For ten minutes her thoughts have something else to hold.",
            'Then she writes to the companion: "I can\'t stop checking on her. I love her so much it\'s frightening. I feel like something terrible is going to happen and it\'ll be my fault."',
            "The companion answers in her words: *You love her so much that your mind won't stand down, even while she sleeps.* It asks if she'd like to talk with a therapist. She picks **therapist**, reads her words, shares them.",
            'InnerLight rings every checked therapist on call. A therapist named Dr. Celeste Moreau accepts.',
            '"Amara, I\'m Celeste. I work with a lot of new mothers. What you wrote is very common after a birth, and it\'s very treatable. You did the right thing reaching out."',
            "Amara hadn't known it had a name. Celeste explains that anxiety after having a baby happens to many women, that it's not a sign of being a bad mother, and that it gets better with care. She helps her plan a call to her OB that afternoon and suggests a therapist who specializes in new mothers.",
            'Zuri snores loudly in the background. Celeste smiles. "She sounds very alive."',
        ],
        result='Amara called her OB that day and started weekly sessions with a perinatal therapist the next week. By the time Zuri was four months old, Amara was checking on her like a normal, tired parent, not every four minutes. She finished the song in Zenisys. Zuri, now two, calls it "Mama\'s bridge song" and asks for it every night.',
    ),
]


def _md(text):
    """The draft's light marks: **bold**, *italic*, and line breaks."""
    t = _html.escape(text, quote=False)
    t = _re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = _re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    return t.replace("\n", "<br>")


def _e(text):
    return _html.escape(text, quote=True)


def shown_stories():
    by_n = {s["n"]: s for s in STORIES}
    return [by_n[n] for n in SHOWN if n in by_n]


def _actions(count, small=False):
    cls = "ilst-acts ilst-acts-sm" if small else "ilst-acts"
    close = ' data-close="1"' if small else ""
    return (
        '<nav class="%s" aria-label="%s">'
        '<a class="ilst-act ilst-act-talk" href="%s"><span class="ilst-act-t">Talk to a person now</span>'
        '<span class="ilst-act-s">Counselor, therapist or psychiatric care</span></a>'
        '<a class="ilst-act ilst-act-calm" href="%s"><span class="ilst-act-t">Start a calm visit</span>'
        '<span class="ilst-act-s">Photos, sounds and a calm companion</span></a>'
        '<a class="ilst-act ilst-act-pick" href="#ilst-pick"%s><span class="ilst-act-t">%s</span>'
        '<span class="ilst-act-s">%d stories, a few minutes each</span></a>'
        '</nav>'
    ) % (cls, "Next steps" if small else "What would you like to do?", TALK_HREF, CALM_HREF, close,
         "Pick another story" if small else "Pick a story", count)


def _tile(s, count):
    n = s["n"]
    main = s["tags"][0]
    fill, day_t, eve_t = COLORS[main]
    paras = "".join("<p>%s</p>" % _md(p) for p in s["paras"])
    return (
        '<article class="ilst-tile" id="story-{n}" data-tags="{tags}" style="--a:{fill};--at:{day_t};--an:{eve_t};">'
        '<div class="ilst-sum">'
        '<span class="ilst-need">{need}</span>'
        '<h3 class="ilst-title"><button type="button" class="ilst-open" id="story-{n}-btn" aria-expanded="true" '
        'aria-controls="story-{n}-body">{title}</button></h3>'
        '<p class="ilst-who">{who} &middot; {when}</p>'
        '<p class="ilst-hook">{hook}</p>'
        '<div class="ilst-ba"><p class="ilst-b"><span class="ilst-bal">Before</span>{before}</p>'
        '<span class="ilst-arrow" aria-hidden="true">&rarr;</span>'
        '<p class="ilst-af"><span class="ilst-bal">After</span>{after}</p></div>'
        '<p class="ilst-badges"><span class="ilst-res"><span aria-hidden="true">&#10003;</span> Result: {badge}</span>'
        '<span class="ilst-pro">With a {pro}</span></p>'
        '<span class="ilst-more" aria-hidden="true">Read the story</span>'
        '</div>'
        '<div class="ilst-body" id="story-{n}-body" role="region" aria-labelledby="story-{n}-btn">'
        '<button type="button" class="ilst-close" data-close="1">&times; Close this story</button>'
        '<p class="ilst-line">{who} &middot; {needline} &middot; {pro} &middot; {when}</p>'
        '{paras}'
        '<div class="ilst-result"><strong>Result:</strong> {result}</div>'
        '{acts}'
        '</div>'
        '</article>'
    ).format(n=n, tags=" ".join(s["tags"]), fill=fill, day_t=day_t, eve_t=eve_t,
             need=_e(NEED_LABEL[main]), title=_e(s["title"]), who=_e(s["who"]), when=_e(s["when"]),
             hook=_e(s["hook"]), before=_e(s["before"]), after=_e(s["after"]), badge=_e(s["badge"]),
             pro=_e(s["pro"]), needline=_e(s["need"]), paras=paras, result=_md(s["result"]),
             acts=_actions(count, small=True))


def page_inner():
    """The inner HTML for _info_page: actions first, then the label, the six
    privacy tiles, the need chips and the story tiles. STYLE and SCRIPT are
    added to the page's head and end by the route, outside these words."""
    stories = shown_stories()
    count = len(stories)
    ptiles = "".join(
        '<li><a class="ilst-ptile" href="%s"><span class="ilst-num" aria-hidden="true">%d</span>'
        '<span class="ilst-ptext">%s</span><span class="ilst-pgo">%s &rarr;</span></a></li>'
        % (href, i + 1, _e(text), _e(go)) for i, (text, href, go) in enumerate(PRIVACY))
    used = set(t for s in stories for t in s["tags"])
    chips = ['<button type="button" class="ilst-chip" data-need="all" aria-pressed="true">All</button>']
    for key, label in NEEDS:
        if key in used:
            dot = "ilst-dot ilst-dot-smile" if key == "smile" else "ilst-dot"
            chips.append('<button type="button" class="ilst-chip" data-need="%s" data-label="%s" aria-pressed="false" '
                         'style="--a:%s;"><span class="%s" aria-hidden="true"></span>%s</button>'
                         % (key, _e(label), COLORS[key][0], dot, _e(label)))
    tiles = "".join(_tile(s, count) for s in stories)
    return (
        '<div class="ilst" id="ilst">'
        '<h1 class="ilst-h1">How a visit goes</h1>'
        + _actions(count) +
        '<p class="ilst-legal"><a href="%s">Need an attorney? Choose one here &rarr;</a></p>' % LEGAL_HREF +
        '<p class="ilst-label" role="note"><strong>Please know:</strong> %s</p>' % _e(LABEL) +
        '<section class="ilst-priv" aria-labelledby="ilst-priv-h">'
        '<h2 class="ilst-h2 no-jump" id="ilst-priv-h">%s</h2>' % _e(PRIVACY_TITLE) +
        '<ol class="ilst-ptiles">%s</ol></section>' % ptiles +
        '<section class="ilst-pick" id="ilst-pick" aria-labelledby="ilst-pick-h">'
        '<h2 class="ilst-h2 no-jump" id="ilst-pick-h">Pick a story</h2>'
        '<p class="ilst-hint">Tap a need to see the stories that fit it. Tap a story to read it.</p>'
        '<div class="ilst-chips" role="group" aria-label="Show stories about" hidden>%s</div>' % "".join(chips) +
        '<p class="ilst-count" id="ilst-count" aria-live="polite"></p>'
        '<div class="ilst-grid">%s</div></section>' % tiles +
        '<p class="ilst-fallback">If you are in danger right now, or no one is on call in the kind of help you choose: '
        'call or text <a href="tel:988">988</a>, call <a href="tel:911">911</a>, or call <a href="tel:211">211</a> '
        'for local help.</p>'
        '</div>'
    )


STYLE = """<style>
  /* How a visit goes. Day look: white paper, vivid accents. Evening look: deep night blue, the same accents. */
  .wrap:has(.ilst) { max-width:1100px; }
  .ilst { --s-bg:transparent; --s-ink:#14231F; --s-muted:#3E4C63; --s-tile:#FFFFFF; --s-line:#D5DCEE;
    --s-soft:#F2F5FF; --s-before:#FFE8EE; --s-after:#E4F8EA; --s-note:#EEF0FF; --s-talk:#5B3CC4; --s-on-talk:#FFFFFF;
    margin:-26px -22px -22px; padding:22px 18px 22px; border-radius:22px; background:var(--s-bg); color:var(--s-ink); }
  html[data-il-theme="evening"] .ilst { --s-bg:#101833; --s-ink:#EEF3FA; --s-muted:#C5CDE6; --s-tile:#18234A; --s-line:#2E3D6B;
    --s-soft:#1B2752; --s-before:#3B2333; --s-after:#16392B; --s-note:#1E2A57; --s-talk:#A994FF; --s-on-talk:#0F1626; }
  .ilst [hidden] { display:none !important; }
  .il-paper .ilst p, .il-paper .ilst li { color:var(--s-ink); }
  .il-paper .ilst a { color:inherit; }
  .il-paper .ilst .ilst-h1 { font-family:var(--il-serif); font-size:28px; line-height:1.2; color:var(--s-ink); margin:0 0 12px; }
  .il-paper .ilst .ilst-h2 { font-family:var(--il-serif); font-size:22px; color:var(--s-ink); margin:26px 0 12px; padding:0; border:0; }
  /* The three actions: big, first, one tap. */
  .ilst-acts { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin:0 0 10px; }
  .ilst-act { display:flex; flex-direction:column; justify-content:center; gap:3px; min-height:76px; padding:12px 14px;
    border-radius:18px; text-decoration:none !important; font-weight:700; line-height:1.25; box-shadow:0 4px 14px rgba(15,22,38,.14); }
  .ilst-act-t { font-size:18px; }
  .ilst-act-s { font-size:14.5px; font-weight:400; }
  .il-paper .ilst .ilst-act-talk { grid-column:1 / -1; background:var(--s-talk); color:var(--s-on-talk); }
  .il-paper .ilst .ilst-act-calm { background:#14B8A6; color:#0F1626; }
  .il-paper .ilst .ilst-act-pick { background:#FFC93C; color:#0F1626; }
  .ilst-act:focus-visible { outline:3px solid var(--s-ink); outline-offset:3px; }
  @media (min-width:560px) { .ilst-acts { grid-template-columns:repeat(3, 1fr); } .il-paper .ilst .ilst-act-talk { grid-column:auto; } }
  .il-paper .ilst .ilst-legal { margin:0 0 12px; font-size:16px; }
  .il-paper .ilst .ilst-legal a { display:inline-block; min-height:44px; line-height:44px; font-weight:700; text-decoration:underline; text-underline-offset:3px; }
  .il-paper .ilst .ilst-label { background:var(--s-note); border-left:6px solid #9B82FF; border-radius:0 14px 14px 0; padding:12px 14px;
    font-size:16.5px; line-height:1.55; margin:0 0 8px; }
  /* Six privacy tiles. */
  .ilst-ptiles { list-style:none; margin:0 !important; padding:0; display:grid; grid-template-columns:1fr; gap:10px; counter-reset:none; }
  .il-paper .ilst .ilst-ptiles li { margin:0; font-size:inherit; }
  .ilst-ptile { position:relative; display:grid; grid-template-columns:38px 1fr; column-gap:12px; row-gap:6px; height:100%;
    padding:14px 14px 12px; background:var(--s-tile); border:1px solid var(--s-line); border-radius:16px; text-decoration:none !important;
    color:var(--s-ink) !important; }
  .ilst-num { grid-row:1 / span 2; width:38px; height:38px; border-radius:50%; display:flex; align-items:center; justify-content:center;
    font-weight:700; font-size:18px; color:#0F1626; background:#38B6FF; }
  .ilst-ptiles li:nth-child(2) .ilst-num { background:#FF6B5B; } .ilst-ptiles li:nth-child(3) .ilst-num { background:#FFC93C; }
  .ilst-ptiles li:nth-child(4) .ilst-num { background:#9B82FF; } .ilst-ptiles li:nth-child(5) .ilst-num { background:#14B8A6; }
  .ilst-ptiles li:nth-child(6) .ilst-num { background:#3DBE5A; }
  .ilst-ptext { font-size:17px; line-height:1.5; }
  .ilst-pgo { font-size:14.5px; font-weight:700; text-decoration:underline; text-underline-offset:3px; }
  @media (min-width:640px) { .ilst-ptiles { grid-template-columns:1fr 1fr; } }
  @media (min-width:1000px) { .ilst-ptiles { grid-template-columns:repeat(3, 1fr); } }
  /* Need chips. */
  .il-paper .ilst .ilst-hint { font-size:17px; margin:0 0 10px; color:var(--s-muted); }
  .ilst-chips { display:flex; flex-wrap:wrap; gap:8px; margin:0 0 8px; }
  .ilst-chip { min-height:44px; padding:8px 16px; border-radius:999px; border:2px solid var(--a, #9B82FF); background:var(--s-tile);
    color:var(--s-ink); font:700 16px/1.2 var(--il-sans); cursor:pointer; display:inline-flex; align-items:center; gap:8px; }
  .ilst-chip[aria-pressed="true"] { background:var(--a, #9B82FF); color:#0F1626; }
  .ilst-chip:focus-visible { outline:3px solid var(--s-ink); outline-offset:2px; }
  .ilst-dot { width:14px; height:14px; border-radius:50%; background:var(--a); border:2px solid var(--s-tile); flex:0 0 auto; }
  .ilst-dot-smile { background:conic-gradient(#FF6B5B, #FFC93C, #3DBE5A, #38B6FF, #9B82FF, #FF6B5B); }
  .il-paper .ilst .ilst-count { font-size:15px; color:var(--s-muted); margin:0 0 10px; min-height:1em; }
  /* Story tiles. */
  .ilst-grid { display:grid; grid-template-columns:1fr; gap:14px; }
  @media (min-width:640px) { .ilst-grid { grid-template-columns:1fr 1fr; } }
  @media (min-width:1000px) { .ilst-grid { grid-template-columns:repeat(3, 1fr); } }
  .ilst-tile { background:var(--s-tile); border:1px solid var(--s-line); border-top:8px solid var(--a); border-radius:18px;
    box-shadow:0 6px 20px rgba(15,22,38,.10); scroll-margin-top:76px; overflow-wrap:anywhere; }
  .ilst-sum { position:relative; padding:14px 16px 16px; display:flex; flex-direction:column; gap:8px; }
  .ilst-need { align-self:flex-start; padding:3px 12px; border-radius:999px; background:var(--a); color:#0F1626; font-weight:700; font-size:14px; }
  .il-paper .ilst .ilst-title { margin:0; font-family:var(--il-serif); font-size:21px; line-height:1.25; }
  .ilst-open { all:unset; cursor:pointer; color:var(--s-ink); display:block; }
  .ilst-open::after { content:""; position:absolute; inset:0; border-radius:12px; }
  .ilst-open:focus-visible::after { outline:3px solid var(--s-ink); outline-offset:-4px; }
  .il-paper .ilst .ilst-who { font-size:15.5px; color:var(--s-muted); margin:0; }
  .il-paper .ilst .ilst-hook { font-size:17.5px; line-height:1.5; margin:0; font-style:italic; }
  .ilst-ba { display:grid; grid-template-columns:1fr; gap:6px; }
  .ilst-arrow { display:none; }
  .il-paper .ilst .ilst-b, .il-paper .ilst .ilst-af { margin:0; padding:9px 12px; border-radius:12px; font-size:17px; line-height:1.45; }
  .ilst-b { background:var(--s-before); } .ilst-af { background:var(--s-after); }
  .ilst-bal { display:block; font-size:12.5px; font-weight:700; letter-spacing:.06em; text-transform:uppercase; margin-bottom:2px; }
  .il-paper .ilst .ilst-badges { display:flex; flex-wrap:wrap; gap:6px; margin:2px 0 0; }
  .ilst-res { padding:5px 12px; border-radius:999px; background:#3DBE5A; color:#0F1626; font-weight:700; font-size:15px; }
  .ilst-pro { padding:5px 12px; border-radius:999px; background:var(--s-soft); border:1px solid var(--s-line); font-size:15px; }
  .ilst-more { margin-top:4px; font-weight:700; font-size:16px; color:var(--at); text-decoration:underline; text-underline-offset:3px; }
  html[data-il-theme="evening"] .ilst-more { color:var(--an); }
  .ilst-more::after { content:" \\25BE"; text-decoration:none; }
  .ilst-tile.is-open .ilst-more::after { content:" \\25B4"; }
  .ilst-tile.is-open { grid-column:1 / -1; }
  .ilst-body { padding:4px 16px 18px; border-top:1px solid var(--s-line); }
  .ilst-body > p, .ilst-result { max-width:70ch; }
  .il-paper .ilst .ilst-body p { font-size:17.5px; line-height:1.7; margin:0 0 14px; }
  .il-paper .ilst .ilst-body .ilst-line { font-size:15px; color:var(--s-muted); margin:6px 0 12px; }
  .ilst-close { min-height:44px; margin:12px 0 4px; padding:8px 16px; border-radius:999px; border:2px solid var(--s-line);
    background:var(--s-soft); color:var(--s-ink); font:700 16px/1.2 var(--il-sans); cursor:pointer; }
  .ilst-close:focus-visible { outline:3px solid var(--s-ink); outline-offset:2px; }
  .ilst-result { margin:6px 0 16px; padding:14px 16px; border-radius:14px; background:var(--s-after); border-left:6px solid #3DBE5A;
    font-size:17.5px; line-height:1.65; }
  .ilst-acts-sm { margin-top:6px; }
  .il-paper .ilst .ilst-fallback { margin:26px 0 0; font-size:16px; color:var(--s-muted); }
  .il-paper .ilst .ilst-fallback a { font-weight:700; text-decoration:underline; }
  /* Slow, gentle motion only, and none at all with Reduce Motion. */
  @media (prefers-reduced-motion: no-preference) {
    .ilst-tile, .ilst-act, .ilst-ptile { transition:transform .35s ease, box-shadow .35s ease; }
    @media (hover:hover) {
      .ilst-tile:not(.is-open):hover, .ilst-act:hover, .ilst-ptile:hover { transform:translateY(-2px); box-shadow:0 10px 24px rgba(15,22,38,.16); }
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .ilst *, .ilst *::before, .ilst *::after { transition:none !important; animation:none !important; scroll-behavior:auto !important; }
  }
  @media (min-width:700px) {
    .ilst { margin:-34px -38px -28px; padding:30px 34px 28px; }
    .il-paper .ilst .ilst-h1 { font-size:34px; }
  }
</style>"""

SCRIPT = """<script>
(function(){
  var root = document.getElementById('ilst'); if (!root) return;
  var tiles = Array.prototype.slice.call(root.querySelectorAll('.ilst-tile'));
  var reduce = false;
  try { reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch(e) {}
  function go(el){ try { el.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' }); } catch(e) { el.scrollIntoView(true); } }
  function setOpen(t, on){
    var b = t.querySelector('.ilst-open'), body = t.querySelector('.ilst-body'), cue = t.querySelector('.ilst-more');
    b.setAttribute('aria-expanded', on ? 'true' : 'false');
    body.hidden = !on;
    if (on) { t.classList.add('is-open'); } else { t.classList.remove('is-open'); }
    if (cue) cue.textContent = on ? 'Close the story' : 'Read the story';
  }
  tiles.forEach(function(t){
    setOpen(t, false);
    t.querySelector('.ilst-open').addEventListener('click', function(){
      var on = this.getAttribute('aria-expanded') !== 'true';
      tiles.forEach(function(o){ if (o !== t) setOpen(o, false); });
      setOpen(t, on);
      if (on) go(t);
    });
  });
  root.addEventListener('click', function(e){
    var c = e.target.closest ? e.target.closest('[data-close]') : null; if (!c) return;
    var t = c.closest('.ilst-tile'); if (!t) return;
    setOpen(t, false);
    if (c.tagName === 'BUTTON') { t.querySelector('.ilst-open').focus(); go(t); }
  });
  root.addEventListener('keydown', function(e){
    if (e.key !== 'Escape') return;
    var t = root.querySelector('.ilst-tile.is-open'); if (!t) return;
    setOpen(t, false); t.querySelector('.ilst-open').focus();
  });
  var bar = root.querySelector('.ilst-chips'), count = document.getElementById('ilst-count');
  if (!bar) return;
  bar.hidden = false;
  var chips = Array.prototype.slice.call(bar.querySelectorAll('.ilst-chip'));
  function show(need, label){
    var n = 0;
    tiles.forEach(function(t){
      var tags = (t.getAttribute('data-tags') || '').split(' ');
      var keep = need === 'all' || tags.indexOf(need) >= 0;
      if (!keep && t.classList.contains('is-open')) setOpen(t, false);
      t.hidden = !keep; if (keep) n++;
    });
    if (count) count.textContent = need === 'all' ? ('Showing all ' + n + ' stories.') : ('Showing ' + n + (n === 1 ? ' story' : ' stories') + ': ' + label + '.');
  }
  chips.forEach(function(c){
    c.addEventListener('click', function(){
      chips.forEach(function(o){ o.setAttribute('aria-pressed', o === c ? 'true' : 'false'); });
      show(c.getAttribute('data-need'), c.getAttribute('data-label') || 'All');
    });
  });
  show('all', 'All');
})();
</script>"""
