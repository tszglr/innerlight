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
        title='A Crew Boss With No Crew',
        who='Wildland fire crew boss, 33, Diné (Navajo)',
        need='thoughts of suicide, alone after the fire season',
        pro='crisis-trained counselor',
        when='Tuesday, 2:10 a.m.',
        tags=('panic',),
        badge='Safe, with her crew by 3 a.m.',  # suggested wording
        hook='Shiloh Begay has led twenty firefighters out of a burning canyon. Tonight she cannot find the way out of her own head.',
        before='Awake a fourth night in a row, sure she was a burden to everyone',
        after='Safe before 3 a.m., her lead sawyer at the door, the counselor still on the screen.',
        paras=[
            'Shiloh Begay has walked twenty firefighters out of a canyon with flames on both ridges and never once raised her voice. The season ended five weeks ago. The crew scattered home to six states. Her apartment in Flagstaff is so quiet she can hear the refrigerator thinking.',
            "She has not slept a full night since. She stopped answering the crew's group chat. Last weekend she gave her good boots to the rookie and told herself it was generosity. And tonight, at 2:10 in the morning, one sentence will not stop playing: *They'd all be better off without me slowing everyone down.*",
            'A crewmate put InnerLight on everyone\'s phone in August, "for the bad nights." She opens it. One of the founder\'s own photos fills the screen, tall grass under a moon, and she picks **Night crickets**. It sounds so much like fire camp after midnight that her throat closes.',
            'She types: "i keep thinking everyone would be better off without me. i\'m so tired of being in my own head."',
            "The companion answers in her own words, without hurrying her: *You're carrying a thought that you're a burden, and you're worn out from carrying it alone. I'm really glad you told me. A crisis counselor can be with you right now, face to face. Would you like that?*",
            "Her thumb hovers a long time. Then she chooses **crisis-trained counselor**. Her words come up on the screen so she can see exactly what will be shared. She leaves every one of them in and taps **I'm ready to meet them.**",
            'InnerLight rings every checked crisis counselor who is on call, all at once. Her screen says: *Your word is* **summit**. Fifty seconds later a man in a gray hoodie fills the screen, a mug of tea in his hand. "Shiloh? I\'m Marcus. I\'m a crisis counselor, and our word is summit. I\'ve read what you wrote, so you don\'t have to say any of it again. It\'s just you and me in this room."',
            'Marcus asks her straight out: "Are you thinking about suicide?" She says yes. He doesn\'t flinch and he doesn\'t lecture. "Thank you for telling me the truth. Asking doesn\'t put the idea in your head. It lets some of the pressure out. Are you safe right this minute?" She thinks so. He asks whether there is anything near her she might use to hurt herself. There is. Together they decide how to put real distance between her and it, and she does it while he waits, the phone propped against the coffee maker.',
            'Then Marcus does something no one has done in five weeks. He asks about the season. She tells him about the canyon, the crew, the way the quiet afterward feels like a door shutting. "You spent six months being the one everybody leans on," he says. "Then the leaning stopped, and nobody told you that you\'re allowed to lean too. That isn\'t weakness. That\'s a crew boss with no crew."',
            "He asks who on the crew she would want beside her tonight. She doesn't even have to think: Dez, her lead sawyer, who lives twelve minutes away and once carried her pack the last two miles without a word. With Marcus still on the screen, she types: *Dez. Bad night. I'm safe but I don't want to be alone. Can you come?* The answer comes in under a minute: *Boots on. 12 min.*",
        ],
        result='At 2:51 a.m. Dez knocked. Marcus was still there. He said hello, made sure Shiloh wanted Dez to stay, and stayed on until she told him, in her own words, that she was ready to end the room. Dez slept on her couch. By sunrise the sentence that had been playing all night had gone quiet, and Shiloh had said the hardest thing of her life out loud to two people who did not leave. The rookie gave the boots back.',
    ),
    dict(
        n=2,
        title='Her Coffee Cup Is Still on the Counter',
        who='Retired aerospace engineer, 74, widower, wears hearing aids',
        need='thoughts of suicide after losing his wife',
        pro='therapist',
        when='Sunday, 4:40 a.m.',
        tags=('therapy', 'grief'),
        badge='Not alone by sunrise',  # suggested wording
        hook='Eight months after his wife died, Hal Whitaker still has not moved her coffee cup.',
        before='Alone before dawn, sure the useful part of his life was over',
        after='A mobile crisis team at his table by sunrise, his daughter on the line.',
        paras=[
            'Harold "Hal" Whitaker spent thirty-one years in Huntsville, Alabama, making sure rockets went exactly where they were supposed to go. He can still do orbital math in his head. What he cannot do, eight months after his wife Loretta died, is move her coffee cup off the counter. It has her lipstick on the rim.',
            'He has stopped cooking. He has stopped going to Thursday dominoes. He has started telling himself that he finished his work, raised his daughter, buried his wife, and that whatever is left is just waiting. At 4:40 on a Sunday morning, sitting at the kitchen table in his robe, that thought has turned into something darker and much more certain.',
            'His granddaughter set up InnerLight on his tablet at Thanksgiving and made the letters big for him. He turns his hearing aids up, chooses **Evening birds** because Loretta fed the birds, and types slowly with one finger: "My wife is gone. I don\'t see the point of me anymore. I have been thinking about ending it."',
            "The companion answers gently, in his own words: *You lost Loretta, the days have gone empty, and tonight you're thinking about ending your life. I'm so glad you wrote that down instead of keeping it in. A licensed therapist can be with you right now. Would you let one sit with you?*",
            'He picks **therapist**. He reads his words, adds one line, *I have not told my daughter*, and taps **I\'m ready to meet them.** InnerLight rings every checked therapist on call. His screen says *Your word is* **orchard**. A woman with silver-streaked hair and a cardigan joins the room. "Mr. Whitaker? I\'m Dr. Farah Siddiqui. I\'m a psychologist, and our word is orchard. I\'ve read what you wrote. You don\'t have to tell it again. I\'m here."',
            'She speaks slowly and clearly, because she notices the hearing aids. She asks him directly whether he plans to end his life tonight. He is honest. Dr. Siddiqui is calm and very clear. "Hal, what you\'re telling me means you shouldn\'t be alone right now. I\'m not going anywhere. With your okay, I\'m going to ask the county\'s mobile crisis team to come and sit with you at your table, and I\'ll stay right here on this screen until they\'re in the room." That is part of her job, and she does it herself, from her own phone, while she keeps talking to him.',
            'He expects to feel ashamed. Instead he feels something loosen. While they wait, she asks him about Loretta. He tells her about the first launch they watched together in 1974, how Loretta cried and pretended it was the wind. Dr. Siddiqui asks what Loretta would say if she walked in right now. Hal laughs for the first time in weeks. "She\'d say, Harold Whitaker, you have not eaten a vegetable since June."',
            '"Then she and I agree on something," says Dr. Siddiqui.',
            'She asks whether there is anything in the house he has thought of using. They agree that it goes out to the porch and stays with the team when they arrive. And she asks, very gently, whether his daughter would want to know about tonight. He\'s quiet a long time. Then: "She\'d want to know."',
        ],
        result='At 5:35 a.m. two people from the mobile crisis team knocked: a nurse, and a peer specialist named Earl who lost his own wife six years ago and still goes to dominoes. Dr. Siddiqui stayed on the tablet until Hal said he felt safe with them. Earl made eggs. With Earl beside him, Hal called his daughter in Denver, who was on a flight by noon. The thought that had felt certain at 4:40 had loosened its grip by sunrise, and Hal was not alone for one minute of it. The coffee cup is still on the counter. Now he puts the birdseed in it.',
    ),
    dict(
        n=3,
        title='Thirty Hours Awake',
        who='Surgical resident, 31, Nigerian American',
        need='thoughts of suicide after a hard shift',
        pro='crisis-trained counselor (after no therapist was free)',
        when='Wednesday, 6:20 a.m.',
        tags=('panic', 'therapy'),
        badge='Safe, and asleep by 8',  # suggested wording
        hook='Dr. Elijah Adeyemi has kept people alive for thirty hours straight. Now he is home, and he is the one in danger.',
        before='Home after a 30-hour shift, afraid that asking for help would end his career',
        after='Safe and asleep by 8 a.m., his partner home, his fear about his license answered.',
        paras=[
            'Dr. Elijah Adeyemi is a third-year surgical resident in Chicago. Last night, around hour twenty-two of a thirty-hour shift, a patient he had fought for since spring died on his table. Nobody did anything wrong. He still drove home certain that he had.',
            "At 6:20 in the morning he is sitting on the edge of his bed in his scrubs. He hasn't eaten since yesterday's lunch. His partner, Theo, an air traffic controller, is still on his night shift. And a thought Elijah has had quietly for months is suddenly loud: *I could just stop. Nobody would have to watch me fail anymore.*",
            "The second thought is almost as heavy as the first. *If I tell anyone, I'll lose my license.*",
            'He opens InnerLight because it does not belong to the hospital. The screen fills with one of the founder\'s photos, early morning light on a lake, and he chooses **Morning mist**. He types: "surgeon. bad night. patient died. i keep thinking about ending my life. scared if i tell anyone i lose everything."',
            "The companion reflects him back, plainly: *You've been awake thirty hours, you lost a patient you fought hard for, and you're having thoughts of suicide, and you're afraid that asking for help will cost you your career. Thank you for telling me. You deserve care too. Would you like to talk with a person right now?*",
            'He chooses **therapist** and shares his words. InnerLight rings every checked therapist on call. Two minutes pass. InnerLight tells him plainly: *No therapist has answered yet. A crisis-trained counselor is on call right now. Would you like me to ring them?* The free lines, 988, 911 and 211, sit at the bottom of the screen in case he needs them. He taps yes.',
            'The word **beacon** appears. Forty seconds later a woman with a headset and a thick braid fills the screen. "Elijah? I\'m Lucía. I\'m a crisis counselor, and our word is beacon. I\'ve read everything you wrote. You don\'t have to explain your night to me."',
            'She asks him directly whether he is thinking about suicide and whether he is safe right now. He tells her the truth. She asks if there is anything within reach he could use to hurt himself. There is, and together they put it out of his reach while she waits. Then she takes on his second fear head on. "What you say in this room stays between you and me. The only time I would ever act is if someone\'s life were in immediate danger, and if that happened I would tell you first. Asking for help is not a mark against you. You\'re doing what you would tell any patient to do."',
            'Elijah puts his face in his hands. "I tell my patients that every week."',
            '"Then you know it\'s true," Lucía says.',
            "They talk about the patient. About how surgeons carry losses no one sees. About the fact that he has had these thoughts for months and powered through them alone. She asks who could be with him this morning. Theo's shift ends at seven. With Lucía still on the screen, Elijah texts him: *Hard night. I'm safe. I'm talking to a counselor. Please come straight home.* Theo writes back: *Leaving now. I love you.*",
        ],
        result='Theo walked in at 7:15 still wearing his badge. Lucía said hello, made sure Elijah wanted him there, and stayed until Elijah said he was ready to end the room. Theo made toast. By 8 a.m. Elijah was asleep for the first time in a day and a half, with someone beside him who knew the whole truth. The fear that had kept him silent for months had been answered by a real person in the first hour he asked. He still has his license. He still has his life.',
    ),
    dict(
        n=4,
        title="The Address He Didn't Want to Know",
        who='High school wrestling coach and shop teacher, 56',
        need='afraid he might hurt someone',
        pro='psychiatrist',
        when='Friday, 11:50 p.m.',
        tags=('grief', 'meds'),
        badge='Everyone safe tonight',  # suggested wording
        hook='For four years Dale Kowalczyk has tried not to hate the man who killed his son. Tonight he is losing that fight, and it frightens him.',
        before='Alone in the garage, scared of what his anger might make him do',
        after='Everyone safe, his wife beside him, and a psychiatrist who told him he did the right thing.',
        paras=[
            'Dale Kowalczyk has coached high school wrestling in Spokane, Washington, for twenty-six years. He teaches boys how to lose with dignity and win without cruelty. Four years ago a drunk driver ran a red light and killed his son, Tyler, nineteen years old, on his way home from work. On Tuesday, the driver was released from prison.',
            'Tonight, at 11:50 p.m., Dale is sitting on an overturned bucket in his garage. An hour ago he caught himself searching online for where the man lives now. He found it. He closed the phone so fast he nearly dropped it. Since then a picture keeps forcing its way into his mind, of hurting that man, and the part of Dale that is still a coach and a father is terrified of it.',
            "He has never hit anyone outside a wrestling mat in his life. He does not want to start. He just doesn't know how to make the picture stop.",
            'His wife, Carol, is asleep upstairs. He opens InnerLight, ignores the photos, and types fast: "the man who killed my son got out. I keep thinking about hurting him. I don\'t want to. I\'m scared of myself."',
            "The companion doesn't recoil and doesn't judge. *You're carrying four years of grief and a rage that just got new fuel, and you're frightened by the thoughts it's bringing. Reaching out instead of acting on them is exactly what keeps everyone safe. Would you like to talk with a psychiatrist right now?*",
            "He chooses **psychiatrist**. He reads his words. Every instinct says delete them. He leaves them in and taps **I'm ready to meet them.**",
            'InnerLight rings every checked psychiatrist on call. The word **anchor** appears. A woman in a dark blazer joins the room, her voice low and steady. "Mr. Kowalczyk, I\'m Dr. Folasade Bankole. I\'m a psychiatrist, and our word is anchor. I\'ve read what you wrote. I want to start by saying this: you did the right thing by reaching out."',
            'Then she asks the careful questions, one at a time. Does he intend to hurt this man? "No. God, no. That\'s why I\'m here." Has he gone near him? No. Has he made any plan? No. Has he ever hurt anyone? Never. She tells him the truth plainly, the way he tells his wrestlers the truth. "Having a frightening thought is not the same as wanting to act on it, and it is very far from doing it. I also want you to know one thing up front: if I believed someone was in immediate danger, the law asks me to act to protect them, and I would tell you before I did. Right now, you and I are going to make sure it never comes to that."',
            'She asks whether there is anything in the house he is worried about. There is one thing. She asks whether Carol could hold on to it tonight. Dale climbs the stairs with the doctor still on the screen and wakes his wife.',
            "Carol sits on the bed in her nightgown and listens to Dr. Bankole explain, kindly, what is happening. Carol doesn't flinch either. She takes the one thing Dale was worried about, and with the doctor still there, they agree it goes to her brother's house first thing and stays there.",
            'Then Dr. Bankole names what is underneath. "Dale, you never got to grieve Tyler. You went straight to the trial, then the sentencing, then four years of holding it together for your students. Rage is often grief with nowhere to go. This is treatable, and you don\'t have to carry it by yourself."',
            'Dale cries harder than he did at the funeral. Carol holds on.',
        ],
        result="By 1:00 a.m. the picture that had been forcing itself into Dale's mind had faded to almost nothing, and he slept beside Carol. Nobody was hurt, not the man who was released, not Dale, not anyone. Before the room closed, Dr. Bankole offered to see him again herself and set the time with him right there. Dale did not have to call anyone or book anything. The man who killed his son is still a stranger to him, and Dale has decided he will stay one.",
    ),
    dict(
        n=5,
        title='Nine Days Behind Closed Blinds',
        who='Court interpreter, 45, Puerto Rican, the Bronx',
        need='severe depression',
        pro='psychiatric nurse practitioner',
        when='Monday, 1:30 p.m.',
        tags=('meds', 'therapy'),
        badge='Out of bed, not alone',  # suggested wording
        hook='Rosa Delgado has given voice to hundreds of people in court. For nine days she has barely been able to speak for herself.',
        before='Nine days in bed, not eating, wishing she would not wake up',
        after='Sitting up, eating soup with her sister, treatment started in the same hour.',
        paras=[
            "Rosa Delgado is a court interpreter in the Bronx. She has stood beside frightened people at the worst moments of their lives and given them a voice in two languages. For nine days she has not gone to work. The blinds are closed. There are four unopened containers of her sister's rice and beans in the refrigerator. She has showered once.",
            "It isn't sadness, exactly. It is heavier than sadness. Getting up to use the bathroom feels like climbing a staircase in wet clothes. Food tastes like paper. And a quiet thought has started showing up every morning: *It would be easier not to wake up.*",
            'At 1:30 on a Monday afternoon, still under the blanket, she opens InnerLight. She doesn\'t have the strength to choose a sound, so the room chooses one for her, **Rain on leaves**, soft, with a photo of wet green grass. She types in pieces: "cant get out of bed. 9 days. dont eat. sometimes i wish i wouldnt wake up. i dont know whats wrong with me."',
            "The companion takes her own words seriously and gives them back to her gently: *For nine days your body and mind have felt too heavy to move, food has lost its taste, and you're having thoughts of not waking up. That sounds exhausting, and it is not your fault. A psychiatric professional can see you right now. Would you like that?*",
            "Rosa picks **psychiatric nurse practitioner**. She doesn't change a word. **I'm ready to meet them.**",
            'InnerLight rings every checked psychiatric nurse practitioner on call. The word **harbor** appears. A woman with red curls and reading glasses joins the room. "Rosa? I\'m Bridget O\'Malley. I\'m a psychiatric nurse practitioner, licensed in New York, and our word is harbor. I\'ve read what you wrote, so you don\'t have to find the energy to say it again. You can stay right where you are. You don\'t even have to sit up."',
            'Rosa almost cries from that sentence alone.',
            "Bridget asks careful questions and waits for every answer. Sleep, appetite, how long, whether this has happened before (once, after her father died), any medicines, any alcohol. She asks directly whether Rosa has thoughts of suicide. Rosa says she wishes she wouldn't wake up, but she has no plan and no intention. Bridget believes her, and checks again later anyway.",
            'Then Bridget names it. "Rosa, what you\'re describing sounds like a major depression, and a severe one. It is a medical illness. It lies to you. It tells you you\'re lazy and that you\'ll always feel this way. Neither one is true. It responds to treatment, and we can start today."',
            'They talk through a medicine, what it does, how long it takes, what side effects can happen. Rosa says yes. Bridget sends the prescription to the pharmacy on Rosa\'s corner, then calls the pharmacy herself, while still on the screen, to ask them to deliver it to Rosa\'s door. "You are not walking to a pharmacy today," she says. "Today your only job is to let people help you."',
            "Then Bridget asks who is close by. Her sister, Marisol, lives two floors up and has been leaving food at the door all week. With Bridget still there, Rosa sends one line: *Mari, can you come down? I'm talking to someone. I need you.* Marisol is at the door in four minutes, still holding a spoon.",
        ],
        result='Bridget spoke with both sisters, made sure Rosa felt safe and wanted Marisol to stay, and stayed on until Rosa said she was ready to end the room. Marisol opened the blinds halfway. Rosa sat up and ate a whole bowl of soup for the first time in nine days, then a second one. The medicine was delivered to her door at 4:10 p.m. Before the room closed, Bridget set a time to check in with Rosa herself later that week, so Rosa would not have to call anyone. The heaviness did not vanish that afternoon, but for the first time in nine days, Rosa was not under it alone.',
    ),
    dict(
        n=6,
        title='Eleven Days Without Saying a Word Out Loud',
        who='Cybersecurity analyst, 29, Lebanese American',
        need='deep loneliness',
        pro='therapist',
        when='Christmas Eve, 5:15 p.m.',
        tags=('therapy', 'smile'),
        badge='Heard her own voice again',  # suggested wording
        hook='Nadia Haddad protects a whole power company from hackers. On Christmas Eve, she realized she had not spoken out loud in eleven days.',
        before='Alone in the Alaska dark, invisible to everyone',
        after='Laughing out loud, then crying with her grandmother on a video call.',
        paras=[
            'Nadia Haddad moved to Anchorage in August for the best job of her career: guarding the computer systems of an electric company that keeps half of Alaska warm. She works from home. She is very, very good at it. In December the sun sets before four.',
            'On Christmas Eve at 5:15 p.m., she ordered soup through an app, the driver left it at the door, and she realized she had not spoken a single word out loud in eleven days. Not to a cashier. Not to a neighbor. Not even to herself. She tried saying "hello" to the empty kitchen, and her voice cracked like it belonged to somebody else.',
            "Her family in Michigan thinks she's thriving. She hasn't called her grandmother since October because she didn't want to admit she has no friends here. Tonight a thought sits on her chest: *If I disappeared, nobody would notice for weeks.*",
            'She opens InnerLight and chooses **Birds by the sea**, because it is the opposite of an Anchorage night. She types: "I haven\'t spoken out loud in 11 days. It\'s christmas eve. I feel like I\'m invisible. I\'m scared of how empty this is."',
            "The companion reflects her gently: *You've gone eleven days without hearing your own voice, it's Christmas Eve, and the loneliness is so big it frightens you. That's real pain, and it makes sense. A therapist can be with you right now, face to face, so you don't have to spend tonight unheard. Would you like that?*",
            'She chooses **therapist**. She reads her words, then adds: *I know this is a small problem.* She looks at it for a moment and deletes it. She shares the rest.',
            'InnerLight rings every checked therapist on call. The word **sparrow** appears. A man in a red sweater with tiny reindeer on it joins the room and immediately looks embarrassed. "Nadia? I\'m Dr. Desmond Clarke. I\'m a therapist, and our word is sparrow. My niece gave me this sweater, and I promised to wear it all day. I\'ve read what you wrote. And I\'d really like to hear your voice, if you\'re willing."',
            'Nadia opens her mouth and laughs, out loud, a real sound, the first one in eleven days. Then she bursts into tears. Desmond waits. "There it is," he says softly. "That\'s your voice. It still works."',
            'He asks plainly whether the thought about disappearing means she\'s thinking of suicide. She says no, she just feels erased. He believes her and keeps listening. For fifty minutes they talk about the move, the dark, the shame of being lonely when everyone back home thinks she\'s living a big adventure. Desmond tells her that loneliness is one of the most common pains there is, and one of the most hidden, and that it hurts the body the way hunger does. "You didn\'t fail at moving," he says. "You moved somewhere dark and far, and nobody was there to catch you yet. That\'s a different thing."',
            'Then he asks the question she has been avoiding. "Who would you want to hear your voice tonight?"',
            '"My teta," she says. Her grandmother, in Dearborn, who stays up late every Christmas Eve cooking for the whole family. Desmond asks if she\'d like to call her now, while he\'s still here in case it gets hard. She does.',
        ],
        result='Her grandmother answered on the second ring, flour on her hands, and cried "habibti" so loudly that Desmond, still on the other screen, wiped his eyes and said goodnight with a wave. Nadia spent the next three hours on video with her grandmother, two aunts and a cousin who kept stealing the phone. She talked so much her voice went hoarse. She ended Christmas Eve having heard her own voice hundreds of times, with a family that now knows the truth and calls every night at nine, Alaska time.',
    ),
    dict(
        n=7,
        title='The Night the Door Came Off',
        who='Retired accountant, 68, Filipina, raising her grandson',
        need='illegal lockout, on a cold night',
        pro='housing / tenant attorney',
        when='Tuesday, 8:40 p.m.',
        tags=('money', 'family'),
        badge='Door back on by 9:25',  # suggested wording
        hook='It was 41 degrees in Houston, and the landlord was taking her front door off its hinges.',
        before='Her front door coming off, her grandson in pajamas, nowhere to go',
        after='Door back on its hinges by 9:25, her attorney in writing to the landlord.',
        paras=[
            'Lourdes Dimaculangan kept the books for a shipping company in Houston for thirty-eight years and never once paid a bill late. Then her pension deposit got held up by a bank error, and her rent was six days late. At 8:40 on a Tuesday night, with the temperature at 41 degrees, her landlord showed up with a drill and started taking her front door off its hinges.',
            'Her grandson, Migo, ten years old, stood in the hallway in his dinosaur pajamas asking, "Lola, where are we going to sleep?"',
            'Her hands were shaking so badly she could barely hold her phone. Migo had set up InnerLight for her, in Tagalog, after his mother\'s funeral. She opened it and typed half in Tagalog, half in English: "Landlord taking off my door right now. Rent 6 days late. My grandson is here. It is cold. Please help me."',
            "The companion did not waste her time. *Your landlord is removing your door tonight, your grandson is with you, and you're frightened. You can talk with an attorney right now. Would you like that?* She chose **attorney**, then **housing / tenant attorney**. She saw her words and sent them as they were.",
            'InnerLight rang every checked housing attorney on call. The word **maple** appeared. A man with a tired tie and kind eyes joined the room. "Mrs. Dimaculangan, I\'m Daniel Cho. I\'m a tenant attorney licensed in Texas, and our word is maple. I\'ve read what you wrote. Are you and your grandson safe right now?"',
            '"Yes, but the door," she said, turning the phone so he could see the landlord on a stepladder.',
            '"Can you put me on speaker and hold me up so he can see me?"',
            'She did. Daniel\'s voice got calm and very formal. "Sir, my name is Daniel Cho. I\'m Mrs. Dimaculangan\'s attorney. I need to let you know that Texas law does not allow a landlord to remove a tenant\'s door to force them out, except for a real repair. Doing it over late rent can make you pay her damages, a penalty set by law, and her attorney\'s fees. Nobody wants that tonight. I\'m asking you to put the door back on now."',
            'The drill stopped. The landlord argued a little. Daniel listened, then repeated, in the same calm voice, exactly what the law says. The landlord looked at Migo in his dinosaur pajamas. He looked at the phone. He started putting the hinge pins back in.',
            'While they waited, Daniel asked Lourdes about the rent. She explained the bank error and showed him the bank\'s own email saying the deposit would clear Friday. "Good," he said. "That helps you. May I have his email? I\'ll write to him myself tonight, so all of this is in writing and you don\'t have to argue with anyone."',
            'Migo, who had been very quiet, leaned toward the screen. "Are you a real lawyer?"',
            '"I\'m a real lawyer," Daniel said. "I\'m also a real person who doesn\'t want you to be cold."',
        ],
        result="At 9:25 p.m. the door was back on its hinges and the landlord was gone. Before the room closed, Daniel sent the landlord a short letter by email, with a copy to Lourdes, saying that he represented her, what the law requires, and that the rent would be paid when the bank's deposit cleared. Lourdes did not have to make a single call. Migo fell asleep on the couch under three blankets, holding the phone. The deposit cleared Friday, and the rent was paid. The landlord has been very polite ever since.",
    ),
    dict(
        n=8,
        title='Eleven Minutes Before He Comes Back',
        who='Kindergarten teacher, 31',
        need='threatened at home by his partner',
        pro='family law attorney',
        when='Saturday, 11:40 p.m.',
        tags=('family', 'panic'),
        badge='Protected by 1 a.m.',  # suggested wording
        hook='"Nobody believes a man," Owen typed. The attorney who answered believed him in the first ten seconds.',
        before='Shaking in a wrecked kitchen, waiting for his partner to come back',
        after='Officers at the door, an emergency protective order granted before 1 a.m.',
        paras=[
            "Owen Gallagher teaches kindergarten in Sacramento. He is the teacher who keeps spare mittens in his desk and knows every child's favorite dinosaur. At 11:40 on a Saturday night he is standing in his kitchen among broken plates.",
            'His partner, Kyle, put a fist through the cabinet door an hour ago, grabbed Owen by the collar, and said he would be back tonight to "finish this." Then he left. It isn\'t the first time. It is the first time Owen has been this afraid.',
            'He hasn\'t called anyone. He keeps thinking: *Nobody believes a man. They\'ll laugh at me.* He opens InnerLight and types, hands shaking: "partner wrecked the kitchen, grabbed me, said he\'s coming back tonight. i\'m scared. nobody believes men about this."',
            "The companion believed him immediately. *Your partner hurt you, broke things, and said he's coming back, and you're afraid. What you're describing is serious and it is not your fault. Would you like a family law attorney with you right now? If you're in danger this second, 911 is always there.*",
            'He picks **family law attorney**. He sees his words and leaves them all in. InnerLight rings every checked family law attorney on call. The word **willow** appears. A woman in reading glasses, a legal pad already on her desk, joins the room. "Owen? I\'m Gloria Fuentes. I\'m a family law attorney licensed in California, and our word is willow. I believe you. Is the door locked, and do you know where he is?"',
            "The door is locked. He doesn't know where Kyle is.",
            '"Here\'s what I want you to know," Gloria says, steady and fast. "In California, when police respond to something like this, an officer can call an on-call judge at any hour, even tonight, and ask for an Emergency Protective Order. It can order him to stay away from you and out of the home right away. You don\'t have to wait until Monday. With your okay, I\'ll call the police myself, right now on my other line, and I\'ll stay on this screen with you the whole time."',
            'He says yes. Gloria calls. She gives the dispatcher his address and explains what happened, calmly, while Owen sits on the floor with his back against the refrigerator. She keeps talking to him. She asks about his class. He tells her about a five-year-old named Ruby who believes, with complete confidence, that she is part bat. Owen almost smiles.',
            'Eleven minutes later, there are two knocks at the door. "Sacramento Police." Owen looks at Gloria on the screen. "It\'s okay," she says. "Let them in. I\'m right here."',
            'With Owen\'s permission, Gloria speaks to the officer on the screen. She is precise. She lists what Owen told her, the threat, the grab, the broken cabinet, and asks the officer to request an Emergency Protective Order. The officer looks at the cabinet, then at Owen\'s collar, torn at the seam. "Yes, ma\'am," he says. He steps outside to call the judge.',
        ],
        result='At 12:48 a.m. the judge granted the Emergency Protective Order by phone. It ordered Kyle to stay away from Owen and out of the home, starting immediately. The officers stayed until a locksmith on call changed the lock, and they gave Owen his copy of the order. Gloria stayed on the screen until the last officer left and Owen told her he felt safe enough to sleep. He did not have to call anyone else, find a court, or wait for Monday. He slept with the lights on, but he slept. On Monday, Ruby asked why Mr. Gallagher looked so happy. "Because I\'m safe," he said, and she accepted that completely.',
    ),
    dict(
        n=9,
        title='The Conductor Who Raised His Voice',
        who='Retired high school orchestra conductor, 63, Japanese American',
        need='caregiver exhaustion',
        pro='crisis-trained counselor',
        when='Thursday, 4:05 a.m.',
        tags=('panic', 'family'),
        badge='Not alone in the hard part',  # suggested wording
        hook='For fourteen months Kenji Sato has cared for his wife day and night. At 4 a.m. he snapped at her, and he cannot forgive himself.',
        before='Shaking in the kitchen, sure he had become a monster',
        after='Back at her side, forgiven in her own words, his daughter on the way.',
        paras=[
            'Kenji Sato conducted the orchestra at a Portland high school for thirty-four years. He could hear one flat violin in a room of sixty players. For fourteen months, since his wife Emiko was diagnosed with ALS, he has done everything at home: the lifting, the feeding, the turning in the night. He has not slept more than three hours at a time in a year.',
            'At 3:50 this morning, Emiko needed to be turned for the third time. Kenji heard himself say, loud and sharp, "I can\'t do this anymore!" He saw her eyes. Then he walked into the kitchen and started shaking.',
            '*Who yells at a dying woman? What kind of man have I become?*',
            'At 4:05 a.m. he opens InnerLight and types: "I yelled at my wife. She has ALS. I have not slept in a year. I feel like a monster. I don\'t know how much longer I can do this."',
            "The companion slows him down: *You've cared for her alone for fourteen months without real sleep, and tonight your exhaustion came out as a shout, and now you're ashamed. Being this tired is not the same as being a monster. A crisis counselor can be with you right now. Would you like that?*",
            'He picks **crisis-trained counselor**. He reads his words, wants to delete *monster*, decides it\'s the truth of how he feels, and taps **I\'m ready to meet them.** InnerLight rings every checked counselor on call. The word **valley** appears, and a young man with round glasses joins the room. "Mr. Sato? I\'m Bao. I\'m a crisis counselor, and our word is valley. I\'ve read what you wrote. You don\'t have to tell me again."',
            'Bao asks carefully. "Sometimes, when people are this worn down, they have frightening thoughts, about hurting themselves or about the person they love. Are you having any thoughts like that?" Kenji says no, he just wants to sleep, and he is terrified he\'s failing her. Bao believes him, and says so.',
            'Then Bao gives him something he hasn\'t heard in fourteen months. "What you\'re describing has a name. Caregiver exhaustion. It happens to the most devoted people, and it happens because they\'re devoted. You raised your voice once, at 4 a.m., after a year without sleep. That isn\'t who you are. It\'s how tired you are."',
            'Kenji covers his face. Bao waits. Then he asks a gentle question. "Would you like to go back to her? I can come with you."',
            'Kenji carries the phone back to the bedroom. Emiko is awake. She can no longer speak, but she types with her eyes, on the screen mounted to her bed, and the device reads her words aloud in a calm computer voice.',
            '*You are allowed to be tired. Come here.*',
            "Kenji sits on the bed and holds her hand, and for a while nobody says anything. Then Emiko's eyes move again. *Hello, Bao. Thank you for being with my husband.* Bao, who has had a long night himself, has to take off his glasses for a second.",
            "Emiko has one more thing to say. Their daughter, Aiko, has offered for months to take weekend nights, and Kenji has always refused. Emiko doesn't ask him this time. She sends Aiko a message herself, with her eyes: *Your father needs you. Please come today.*",
        ],
        result="Aiko replied at 4:31 a.m.: *I'm coming at 7. I'm staying the weekend.* Bao stayed on the screen until Kenji said he was calm and ready to end the room. Kenji fell asleep in the chair beside Emiko's bed, holding her hand, and slept until Aiko let herself in. He did not have to arrange anything. The shout at 3:50 a.m. did not become the story of their marriage. What Emiko said after it did.",
    ),
    dict(
        n=10,
        title='Six Years, One Bottle',
        who='High school principal, 52',
        need='relapse and shame',
        pro='therapist',
        when='Saturday, 1:15 a.m.',
        tags=('therapy',),
        badge='Sober by sunrise, not alone',  # suggested wording
        hook='Joanne Pruitt has been sober for six years. Tonight she bought a bottle, and now she believes she is weak, a fraud, and finished.',
        before='Alone with an open bottle, sure six years had been erased',
        after='The bottle poured out, her sponsor in the recliner, six years still hers.',
        paras=[
            'Joanne Pruitt runs a high school of 1,800 students in Tulsa, Oklahoma. She has broken up fights, talked a senior back into graduating, and given a graduation speech in a thunderstorm. In two weeks she will have been sober for six years. Her coin is in her desk drawer at school.',
            "Tonight, after the worst week of her career, a budget meeting, a parent who screamed at her, and the anniversary of her mother's death, she drove past the liquor store three times and then went in. It is 1:15 a.m. The bottle is open on the kitchen counter. She has had two drinks.",
            'And the voice in her head is merciless. *Weak. Fraud. Everybody who trusted you was wrong. Six years, gone.*',
            'She doesn\'t call her sponsor. She is too ashamed. She opens InnerLight on her laptop instead, chooses **Wind in the trees**, and types: "6 years sober and I just drank. I\'m a principal. I\'m supposed to be the example. I feel so weak and ashamed I can\'t breathe."',
            'The companion responds without a trace of judgment: *You had six years of sobriety, a brutal week, and tonight you drank, and now shame is crushing you. Reaching out right now, instead of hiding, takes real strength. A therapist can be with you right now. Would you like that?*',
            'She picks **therapist**. She reads her words and wants to die of embarrassment, then shares them anyway. InnerLight rings every checked therapist on call. The word **clover** appears. A woman with close-cropped gray hair and gold hoop earrings joins the room. "Joanne? I\'m Dr. Yolanda Greer. I\'m a therapist, and I work with a lot of people in recovery. Our word is clover. I\'ve read what you wrote. First thing: I\'m glad you\'re here."',
            'Dr. Greer asks how much she\'s had, whether she\'s safe, whether she\'s having any thoughts of hurting herself. Two drinks; yes; no, just shame. Dr. Greer nods. "Then here\'s something true. A slip is not the end of recovery. For many people it\'s part of recovery. Your six years did not disappear tonight. Every one of them is still in you. The brain that got you through six years is the same brain talking to me right now."',
            'Joanne starts to cry. "I\'m supposed to be strong for everybody."',
            '"You are strong," says Dr. Greer. "Tonight you\'re also exhausted and grieving. Strong people get to be both."',
            'Then she asks, gently, what Joanne would like to do with the bottle. Joanne looks at it a long time. "Pour it out." She carries the laptop to the sink and does, with Dr. Greer watching. The smell fills the kitchen. Joanne laughs through her tears. "That\'s the most expensive thing I\'ve ever poured down a drain."',
            'They talk about the week, about her mother, about the shame that has been louder than the craving all along. Then Dr. Greer asks the question that matters. "Who in your recovery would want to know about tonight?"',
            '"Bev," Joanne says. Her sponsor, seventy-one, a retired chemistry teacher who once told her that shame is just fear wearing a nicer coat. "But it\'s one in the morning."',
            '"Would Bev rather sleep, or know?" Dr. Greer asks. Joanne knows the answer. With Dr. Greer still on the laptop, she picks up her phone.',
        ],
        result='Bev answered on the third ring and said, "I\'m putting my shoes on." She arrived at 1:50 a.m. in a coat over her nightgown. Dr. Greer said hello to her, made sure Joanne wanted her to stay, and stayed until Joanne said she was ready to end the room. Bev slept in the recliner. Joanne woke up sober, ashamed a little less, and surrounded by the truth instead of hiding from it. Two weeks later she still picked up a coin. It said six years, because that is what it was.',
    ),
    dict(
        n=11,
        title='The Brightest Mind in the Room',
        who='Astrophysics Ph.D. student, 26, Atlanta',
        need='a mind racing out of control, wanting it back',
        pro='psychiatrist',
        when='Wednesday, 3:30 a.m.',
        tags=('meds', 'therapy'),
        badge='Her mind back, by her choice',  # suggested wording
        hook='Imani Brooks can calculate the orbit of a moon no one has named yet. Tonight she cannot slow her own thoughts long enough to sleep.',
        before='Three nights without sleep, thoughts racing, scared of where it was going',
        after='Safe in care by dawn, by her own choice, with a psychiatrist who called ahead for her.',
        paras=[
            'Imani Brooks is in the fourth year of a Ph.D. in astrophysics in Atlanta. She studies the moons of planets around other stars. At twenty-one she was diagnosed with bipolar disorder. For five years, with medicine, she has done brilliant work. Six weeks ago she stopped taking it, because she missed how fast and bright her mind used to feel.',
            'Now it is 3:30 on a Wednesday morning, and she has not slept in three nights. Her whiteboard is covered edge to edge in equations, some genius, some nonsense, and she can no longer tell which. She spent her rent money on telescope parts yesterday. Her thoughts are coming so fast they trip over each other.',
            "And somewhere underneath all that speed, a quieter part of her is scared. *I know this. I've been here before. I want my mind back before it takes me somewhere I can't come back from.*",
            'She opens InnerLight. The photo of a moon shimmering over tall grass stops her for a second. She types fast, all at once: "bipolar. stopped meds 6 wks ago. no sleep 3 nights. thoughts racing. spent rent. I know what this is. I want help before it gets worse. please someone who knows meds."',
            "The companion keeps it simple and calm: *Your mind is racing, you haven't slept in three nights, and part of you recognizes this and wants help now. That's wisdom. A psychiatrist can be with you right now. Would you like that?*",
            'She chooses **psychiatrist**, shares her words, and taps **I\'m ready to meet them.** InnerLight rings every checked psychiatrist on call. The word **island** appears. A man with a salt-and-pepper beard and a steady, slow voice joins the room. "Imani, I\'m Dr. Samuel Reyes. I\'m a psychiatrist licensed in Georgia, and our word is island. I\'ve read what you wrote, all of it. Reaching out right now was a very smart decision."',
            'He asks careful questions, slowly, so her racing mind can keep up. Sleep. Spending. Whether she\'s using alcohol or other drugs (no). Whether she\'s had any thoughts of hurting herself or anyone else (no). Whether her thoughts feel like her own. He tells her honestly what he sees. "This looks like a manic episode, and a strong one. Three nights without sleep is serious, and the safest thing tonight is a full evaluation in person, at a hospital, so you can sleep and get back on treatment safely. I\'d like you to go voluntarily, by your choice. Will you?"',
            'Imani looks at her whiteboard for a long time. "Yes," she says. "Yes."',
            '"Good. Then here\'s what I\'ll do, so you don\'t have to explain any of this to anyone," Dr. Reyes says. "With your permission, I\'ll call the hospital\'s psychiatric emergency team myself, right now, tell them you\'re coming and why, and tell them you chose this." He calls on his other line while she listens.',
            'Then he asks who could drive her. Her roommate, Priya, is asleep across the hall. Imani knocks with Dr. Reyes still on her phone. Priya opens the door, takes one look at the whiteboard, and says, "Okay. Shoes. I\'m driving."',
        ],
        result="Dr. Reyes stayed on Imani's phone the whole drive, keeping her company and keeping it calm. At 4:20 a.m. a nurse met her at the door by name; they were expecting her. Imani chose to stay for five days. She slept fourteen hours the first night, restarted her treatment, and was back at her telescope in January. The equations on the whiteboard? About a third of them turned out to be genuinely brilliant. She kept those. The rest she erased herself, laughing.",
    ),
    dict(
        n=12,
        title='Four Generations and One Letter',
        who='Farmer, 58, Iowa, uses a prosthetic leg',
        need='thoughts of suicide, losing the family farm',
        pro='crisis-trained counselor',
        when='Friday, 3:10 a.m.',
        tags=('money', 'panic'),
        badge='Safe at sunrise, with his neighbor',  # suggested wording
        hook='The farm has been in the Lindgren family since 1911. The bank letter says it has ninety days left.',
        before='Alone at the kitchen table with the bank letter, sure he had failed four generations',
        after='Safe at sunrise, coffee with his neighbor, the letter just a letter again.',
        paras=[
            "Ray Lindgren's great-grandfather broke the ground outside Storm Lake, Iowa, in 1911. Ray has farmed it for thirty-five years, through drought, a flood, and the corn picker accident that took his left leg below the knee in 2009. He was back in the field on a prosthetic in four months.",
            'Yesterday a letter came from the bank. Three bad years and one hailstorm have added up. Ninety days.',
            "It is 3:10 on a Friday morning. Ray has been sitting at the kitchen table since midnight with the letter in front of him and his old dog, Biscuit, asleep on his foot. His wife passed six years ago. His kids are in Denver and Des Moines. And a thought has settled over him like a heavy coat: *Four generations held this land, and I'm the one who lost it. They'd all be better off without me.*",
            'His daughter put InnerLight on his phone last spring. He opens it, squints at the photo of grass in wind, and types with two thick fingers: "bank taking the farm. 4 generations. i failed all of them. been thinking my family would be better off with me gone."',
            "The companion meets him exactly where he is: *You're facing the loss of land your family has worked for over a hundred years, you feel you've failed them, and you're having thoughts that they'd be better off without you. I'm really glad you said it. A crisis counselor can be with you right now. Would you like that?*",
            'He picks **crisis-trained counselor**. He sees his words. Ray has never told anyone a feeling in his life. He shares them anyway.',
            'InnerLight rings every checked counselor on call. The word **meadow** appears. A man with a shaved head and a soft Southern voice joins the room. "Mr. Lindgren? I\'m Jamal Price. I\'m a crisis counselor, and our word is meadow. I grew up on a peanut farm in Georgia, so I know what a bank letter feels like in a farmhouse kitchen. I\'ve read what you wrote. You don\'t have to say it twice."',
            "Jamal asks him directly whether he's thinking about suicide. Ray says yes. Jamal asks whether he's safe right now and whether there's anything around he might use to hurt himself. There is. Ray agrees to put distance between himself and it, and does, with Jamal waiting on the phone.",
            'Then Jamal says something that stops Ray cold. "Your family doesn\'t want the land more than they want their dad, Ray. Farms get lost to weather and banks and prices nobody controls. That isn\'t failing four generations. That\'s surviving the hardest years farming has had in a long time. And this isn\'t over at ninety days. A letter like this is not always the end of a farm. But that\'s a daylight problem. Tonight\'s only problem is getting you to daylight."',
            'Ray wipes his face with the back of his hand. Biscuit thumps his tail.',
            'Jamal asks who else is awake at this hour. Ray almost laughs. "Ana Pérez, next farm over. Dairy. She\'s in the barn by four." Ana\'s family has milked cows on that road for forty years. Jamal asks if Ray would like her company this morning. Ray types the text with Jamal still on the screen: *Ana. Rough night. Bank letter. Could use some company.*',
            "Four minutes later: *Done milking at 5. I'm bringing coffee. Don't you dare make the terrible kind.*",
        ],
        result="Ana's truck pulled in at 5:20 a.m. Jamal stayed on the phone until she was at the table and Ray said, in his own words, that he was safe and ready to end the room. Ana read the bank letter twice, put it face down, and told Ray her father went through the same thing in 1985 and kept the farm. They drank coffee until the sun came up over the east field. The thought that had felt like a heavy coat at 3:10 had come off by sunrise. The letter was just a letter again, and Ray was still there to deal with it.",
    ),
    dict(
        n=13,
        title='Seventeen Years and One Quiet Room',
        who='Man exonerated after 17 years in prison, 46, Milwaukee',
        need='injustice, panic and despair after release',
        pro='therapist',
        when='Sunday, 2:45 a.m.',
        tags=('therapy', 'panic'),
        badge='Slept free, for the first time',  # suggested wording
        hook='Two weeks ago a judge said Hector Salgado was innocent. Tonight, alone in his first apartment, the walls feel like a cell again.',
        before='Awake in his first free apartment, flooded with panic and rage at what was taken',
        after='Calm by 3:40, asleep to the sound of rain, his niece on the way with breakfast.',
        paras=[
            'Hector Salgado was twenty-nine when he was sent to prison for a crime he did not commit. He was forty-six when DNA evidence proved it and a judge in Milwaukee said the words he had written in letters for seventeen years: *wrongfully convicted.* Reporters filmed him walking out into the cold with a paper bag of his belongings. Everyone said, *You must be so happy.*',
            'Two weeks later, at 2:45 on a Sunday morning, he is sitting on the floor of his first apartment, because the bed feels too soft and too open. The quiet is unbearable. There is no count, no buzzer, no voices through the wall. His heart is pounding. His chest is tight. And under the panic is a rage so old it has no bottom: *They took my whole life. My mother died while I was inside. What is the point of being free at forty-six?*',
            "He has a smartphone now. His niece, Daniela, set up InnerLight on it the day he got out. He opens it, and the screen fills with a photo of tall grass and open sky. He chooses **Rain on leaves**. He hasn't heard rain on something soft in seventeen years.",
            'He types slowly, because he is still learning the keyboard: "I was innocent 17 years. now im out and I cant breathe. the quiet is worse than prison. I feel like they erased me and forgot to tell me. whats the point."',
            "The companion does not hurry him or argue: *You spent seventeen years paying for something you didn't do, and now that you're free, the quiet and the rage and the grief are all hitting at once. That is an enormous injustice, and your pain makes sense. A therapist can be with you right now. Would you like that?*",
            'He chooses **therapist**. He reads his words and sends them. InnerLight rings every checked therapist on call. The word **river** appears. A woman with long black hair tied back and a quiet, unhurried way of speaking joins the room. "Mr. Salgado, I\'m Dr. Naomi Whitehorse. I\'m a therapist, and our word is river. I\'ve read what you wrote. I\'m not going to rush you. I\'m just going to be here."',
            'She asks him directly whether *what\'s the point* means he\'s thinking about suicide. He\'s quiet a long time. "Sometimes I think it. Not tonight. Tonight I just can\'t breathe." She thanks him for being honest and tells him she\'ll keep checking, and she does.',
            'Then she helps him breathe. She doesn\'t give him instructions to follow later. She does it with him, right now. They breathe out longer than in, together, until his chest loosens. She asks him to name what he can hear. "Rain. The refrigerator. A car outside. Nobody yelling." His voice breaks on the last part.',
            'Dr. Whitehorse tells him that what he\'s feeling has a name and a reason. "Your body spent seventeen years learning that quiet meant danger. It hasn\'t caught up to your freedom yet. That\'s not weakness. That\'s a body that kept you alive." Then she lets him be angry. He tells her about his mother, about the trial, about every birthday. She doesn\'t tell him to let it go. "You have every right to that anger," she says. "It\'s evidence of how much was taken."',
            "Near 3:30 she asks who he'd want with him in the morning. Daniela, who has begged him to come for breakfast every day since he got out. He's been saying no because he didn't want her to see him like this. With Dr. Whitehorse still on the screen, he texts: *Mija, rough night. Can you come by in the morning?* Daniela must be awake with her baby, because the answer is immediate: *I'll be there at 8 with tamales. Love you Tío.*",
        ],
        result="By 3:40 a.m. Hector's breathing was slow and even. Dr. Whitehorse stayed on until he said he felt calm enough to sleep and was ready to end the room. He lay down on the couch with the window open a crack and the sound of rain on leaves still playing, and he slept for the first time in four nights. At 8 a.m. Daniela knocked, holding tamales and her baby. The baby grabbed Hector's finger and would not let go. The seventeen years were still taken. But that morning, for the first time, he felt free.",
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
        '<p hidden id="ilst-tpl"><span data-k="all">Showing all {n} stories.</span><span data-k="one">Showing 1 story: {label}.</span><span data-k="some">Showing {n} stories: {label}.</span></p>'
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
    if (count) {
      var k = need === 'all' ? 'all' : (n === 1 ? 'one' : 'some');
      var tp = null;
      try { var box = document.getElementById('ilst-tpl'); tp = box && box.querySelector ? box.querySelector('[data-k="' + k + '"]') : null; } catch (e) { tp = null; }
      var tx = tp ? tp.textContent : (k === 'all' ? 'Showing all {n} stories.' : 'Showing {n} stories: {label}.');
      count.textContent = tx.split('{n}').join(String(n)).split('{label}').join(label);
    }
  }
  chips.forEach(function(c){
    c.addEventListener('click', function(){
      chips.forEach(function(o){ o.setAttribute('aria-pressed', o === c ? 'true' : 'false'); });
      show(c.getAttribute('data-need'), (c.textContent || '').trim() || c.getAttribute('data-label') || 'All');
    });
  });
  show('all', 'All');
})();
</script>"""
