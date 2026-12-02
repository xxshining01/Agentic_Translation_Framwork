label prologue4:
    if _in_replay:
        show screen Replayexit
    if SkipIntro:
        jump prologuesex2
    $ outfit = "school"
    stop music fadeout 1.5
    scene bg bedroom with fade

    ". . . "

    ". . . . ."

    play audio "HeartbeatMultiple.mp3"

    "Haa. . . "

    show p8 delusion with flash
    play sound "plap.ogg"

    k "Haaa, do you like that, [m]?"

    k "Watching me have sex with another guy?"

    k "Hehe~"

    stop sound

    
    hide p8 with coom
    play audio "coom.ogg"
    play music sad 

    "Shit."

    "I've masturbated three times already. . . "

    "Ever since our date last week, I haven't been able to function."

    "Every time I look at [k], I start fantasizing. "

    "I'm trying to treat her as normally as I can, but. . . "

    show p8 delusion with flash

    "I can't get this image out of my head. . . !"

    hide p8 delusion with flash

    "We had such a nice time together, so why am I so obsessed with this?"

    k "Heeey~ [m]! Where are you?"

    "[k] calls my name from downstairs."

    "Wait, what time is it!?"

    "Dammit, it's already time to leave for school."

    "I didn't catch any sleep at all."

    m "H-Hold on, [k], I'm coming!"

    k "Jeez, you're never late!"

    k "Hurry up or I'm leaving you behind~!"

    m "F-Fine! Just hold on a sec!"

    "Gh, let's just get ready and get going."

    jump goonthestreet

label goonthestreet:
    $ ex = "sadbigsigh"
    scene bg city street
    show kanade outfit ex at center
    with fade

    k "Blehh another day of school."

    $ ex = "happytalk"

    k "Can't wait 'till we're actually outta here."

    $ ex = "grin"

    "The two of us are walking down the streets on the way to school. {p}We ended up late because of me this time."

    "[k] doesn't look any different from normal. She might even be looking better."

    "But me. . ."

    show wakana talk at left with dissolve
    show kanade at right with shortmove
 
    "Worker" "Yo! You guys late again today?"

    show wakana

    $ ex = "grince"

    "We ended up passing by the local grocery shop. [k] grins and runs up to him."

    play sound "Heartbeat.mp3"

    ". . ."

    $ ex = "happytalkce"

    k "Not my fault today~! It's [m]'s."

    $ ex = "grin"
    show wakana talk

    "Worker" "That so?"

    "Worker" "Hey, [k], my offer's still up, y'know. Come by later and you can pick some stuff up."

    show wakana
    $ ex = "happytalkce"

    k "Ehh~ I dunno. We're not really dyin' for groceries at home."

    $ ex = "grin"

    show wakana talk

    "Worker" "C'mon~ It'll be for free! You just gotta do some favors for me."

    show wakana
    play sound "HeartbeatMultiple.mp3"

    ". . ."

    ". . . . ."

    "What does that mean?"

    "A favor? Is he serious?"

    "And am I crazy or is he checking out her thighs. . ."

    "Tsk. Dammit. {p}I shake my head."

    m "Y-Yeah, yeah, whatever. Let's hurry [k]."

    $ ex = "happytalk"

    k "Sure! See ya later!"
    $ ex = "neutral"

    show wakana talk

    "Worker" "Come by whenever."

    show wakana

    "Did he glare at me for a second? {p}I-I don't know."

    hide wakana with moveoutleft
    show kanade at center with shortmove

    stop sound

    "My head hurts. . ."

    "We passed by even more guys, and every time it looked like they were checking [k] out."

    "And yet she never looked bothered. She just walked like normal."
    $ ex = "pensive"
    $ renpy.pause(1)
    
    
    scene bg school ext day
    $ ex = "neutral"
    show kanade outfit ex at center
    with fade

    "Despite the distractions around me, we finally ended up at the school."

    "I was almost relieved for a second, but I realized that things were going to be way worse here. {p}The fuck is wrong with me. . .? Why am I so bothered {i}now{/i}?"

    "My heart's. . . going really fast right now."

    "I'm scared to go in."

    ". . ."

    "Tsk. C'mon. Man up. Get over it."

    m "You ready, [k]?"

    $ ex = "talk"

    k "Are {i}you{/i}?"

    $ ex = "pensive"

    m "Huh?"

    $ ex = "happytalk"

    k "Nothing. Let's go~!"
    $ ex = "neutral"

    m "R-Right. . ."

    scene bg school hallway day
    show kanade outfit ex at right
    with fade
    
    m "Oof-" with vpunch

    "As soon as I walked through the door, I bumped into one of my classmates."

    $ ex = "talk"

    k "W-Whoa."

    show tanaka talk with dissolve

    tan "Hey, watch it, dude."

    show tanaka

    $ ex = "happytalkce"

    k "Oh, Tanaka! Morning~!"

    $ ex = "happytalk"

    k "What're you doin' outside of class?"

    show tanaka talk

    tan "Just chillin'. I don't care too much."

    tan "What about you guys? Late again?"

    show tanaka

    $ ex = "happytalkce"

    k "Yeah~ As usual. Not on me today, though~"

    $ ex = "neutral"

    show tanaka talk

    tan "Huh. On you, [m]?"

    show tanaka

    m "Y-Yeah. . . "

    "Tanaka. . .  One of the most popular guys in school. Almost as much as Yuuji. . . "

    show tanaka talk

    tan "Really? I know it don't mean much coming from me, but don't get lazy."

    show tanaka htalk

    tan "If you do. . . "

    show tanaka at center with shortmove

    $ ex = "sur-mo"

    "He walks over to [k] and grasps at her hair."

    show tanaka talk

    tan "You might make it easy for me to take her."

    play audio "Heartbeat.mp3"

    $ ex = "sur"

    show tanaka

    "! ! ! ! !"

    $ ex = "happytalkce"

    k "Hey, don't joke around like that~"

    $ ex = "neutral"

    show tanaka talk

    tan "Why not? I should get a chance, too, shouldn't I?"

    show tanaka
    $ ex = "happytalk"

    k "I'm not like that, seriously."

    $ ex = "neutral"

    show tanaka talk

    tan "If you say so."

    show tanaka

    $ ex = "sur"

    "He leans and looks into her eyes."

    show tanaka talk

    tan "I'm serious, though, y'now?"

    show tanaka

    $ ex = "happytalk"

    k "Okay, okay, sure. Can you let us pass so we can get to class, now?"

    $ ex = "neutral"

    show tanaka at center with shortmove

    "Tanaka backs up and puts his hands up."

    show tanaka talk

    tan "Sure thing. "

    show tanaka

    $ ex = "talk"

    k "You should go back to class, too, Tanaka."

    $ ex = "neutral"
    show tanaka talk

    tan "If I was in yours, sure. But I just don't care."

    show tanaka htalk

    tan "And hey, if you ever wanna do something, hit me up."

    hide tanaka with moveoutleft
    show kanade at center with shortmove

    "With that, he walks by us and leaves the school."

    play sound "HeartbeatMultiple.mp3"

    ". . . . ."

    "What the hell. . . "

    $ ex = "talk"

    k "Whew. "
    $ ex = "angrytalk"
    
    extend "Why do they think they can just do that? Do I look that easy?"

    $ ex = "angry"

    m ". . . "

    $ ex = "pensive"

    m ". . . . ."

    $ ex = "talk"

    stop sound

    k "[m]?"

    $ ex = "pensive"

    m "No. You don't. Guys'll just shoot their shot no matter what. . . "

    $ ex = "talk"

    k "Hmm. . .  Okay."

    $ ex = "happytalk"

    k "It's break time, now, so we can just barge in, right?"

    $ ex = "neutral"

    m "I'd love it if you didn't, but that won't stop you, will it?"

    $ ex = "grince"

    k "Nope~ Hehe."

    scene bg classroom day
    show kanade outfit ex at center
    $ ex = "happytalkce"
    with fade

    k "Goooood mornin'~!"

    $ ex = "grin"

    "Classmate C" "Wow, they finally made it."

    show kanade at right with shortmove
    show a happytalk at left with dissolve

    "Anzu" "You took your time today, [k]~"

    show a smile

    $ ex = "happytalk"

    k "Hehe~ It's [m]'s fault today. You guys can finally stop teasing me about being late all the time!"
    $ ex = "grin"
    show a talk

    "Anzu" "Oh really? That isn't like him at all."

    show a smile

    m ". . . Well, we have those days once in a while, right?"

    hide a with dissolve
    show kanade at center with shortmove

    $ ex = "neutral"

    "I walk past everyone and quickly sit in my desk."

    ". . . "

    $ ex = "pensive"

    k ". . . "

    "Sorry, [k]. . .  I just can't focus right now."

    hide kanade with dissolve

    "Anzu" "O-Oh, yeah, Mr. Sanada said he needed to talk to you after school today."

    play sound "Heartbeat.mp3"

    k "Hmm? Why?"

    k ". . . It better not be what I'm thinking."

    "Anzu" "Maybe. I did warn you, [k]."

    k "Aaagh, whatever! I just won't think about it until then."

    "Classmate A" "Don't forget you've got clean up duty with me, too, [k]~!"

    k "I do?! Maaan what about my free time?"

    show mas htalk with dissolve

    "Masaya" "Mornin', [m]. Is that true? Did you oversleep or something?"

    show mas neutral

    m ". . . . ."

    "Masaya" ". . . ?"

    show mas talk

    "Masaya" "Dude?"

    show mas neutral

    m "Sorry, Masaya. Things are just. . .  off for me right now."

    show mas talk

    "Masaya" "Damn."

    "Masaya" "Did your date go bad?"

    show mas neutral

    m "No. . . "

    m "It was really fun. I feel like [k] and I've gotten closer."

    show mas talk

    "Masaya" "Huh? So why're you so down?"

    show mas neutral

    ". . . Should I tell him?"

    "Maybe I wouldn't feel so shit if I actually got this off my chest."

    "But. . .  it'd just be awkward to tell him."

    m "It's just-"

    k "{size=+10}Huh!? Another one opened!?" with vpunch
    hide mas
    show p1 flash with dissolve

    play audio "HeartbeatMultiple.mp3"

    "Classmate C" "{i}*whistle*{/i}"

    "Classmate A" "Fuck, man."

    "Classmate B" "God, I wanna fuck her so bad~!!!"

    "Classmate D" "Doesn't she seem hotter, too? [m]'s probably railing her every night to make her that hot."

    "Classmate E" "'Zat how that works?"

    "Classmate D" "No. Doesn't change shit, though."

    "Classmate D" "She needs a train run on her immediately."

    m ". . . "

    m ". . . . ."

    "Masaya" ". . . Again, huh? She's way too carefree."

    "Masaya" "You gonna fix her up again?"

    m ". . . . ."

    "Masaya" ". . . "

    "Anzu" "H-Hey! No need to shout!"

    "Anzu" "And watch yourself. The boys are checking you out."

    hide p1 with dissolve

    "Anzu shoots up and plants [k] down in her seat."
    $ ex = "happytalkce"
    show kanade outfit ex at center with dissolve    

    k "Aw, it's fine. It doesn't matter~"

    $ ex = "grin"

    m ". . . "

    "My dick is so hard right now."

    "Anzu" "C'mon, it should matter! What about [m]?"

    $ ex = "happytalk"

    k "He said it was fine!"

    m ". . . !"

    $ ex = "grin"

    "[k] turns around, a full smile on her face. And we lock eyes."

    $ ex = "sur"

    $ renpy.pause(1)

    $ ex = "pensive"

    "Her happy expression immediately changes."

    "I look away immediately."

    "I'm so fucked."

    "I need to do something about this. . .  "

    "But I don't know what. . . !"

    scene bg classroom day
    show kanade outfit ex at right 
    show haruto at left
    with fade

    "Despite my frustrations, school came and went like normal. . . "

    "According to schedule, [k] and one of our classmates has to clean up the room."

    show haruto htalk

    "CLassmate A" "So, like, what'd you do over the weekend?"

    show haruto

    "And. . .  he's been trying to flirt with her for the past thirty minutes."

    $ ex = "sideeye"

    k ". . . "

    $ ex = "talk"

    k "Went on a nice date with [m]."

    $ ex = "pensive"
    show haruto talk

    "Classmate A" "O-Oh, really?"

    show haruto pis

    "He glares at me for a second before smiling back at [k]."

    show haruto htalk

    "Classmate A" "Hey, I've never actually introduced myself, right?"

    show haruto
    $ ex = "talk"

    k "Even though we've been in the same class for years."
    $ ex = "pensive"
    show haruto htalk

    "Classmate A" "True, true. Can't blame me, though! "

    "Classmate A" "It's tough on guys like me to talk with someone as popular as you."

    "Classmate A" "I'm Haruto. "

    $ ex = "angry"

    play sound "Heartbeat.mp3"

    har "Y'know, we should hang more! There are some cool spots in the city no one knows about."

    show haruto

    m ". . . "

    $ ex = "angrytalk"

    k "Hey. You're trying too hard." 

    k "Stop flirting with me so we can get this done sooner."
    $ ex = "sadbigsigh"
    k "I wanna go home!"
    $ ex = "poutce"

    show haruto talk

    har "S-Sure."

    show haruto

    "I just got excited seeing someone hit on [k]."

    "Right in front of me."

    "? ? ?" "[k]. Are you still here?"

    show kanade at pop
    $ ex = "sur"

    "The door opens and our teacher walks in, followed by another student."

    "[k] immediately tenses up."

    $ ex = "pensive"

    "Mr. Sanada" "Ah. Haruto. Sorry, can we get some privacy? You're free to go for today."

    show haruto htalk

    har "R-Right. Sure. "

    har "See ya later, guys."

    hide haruto with moveoutleft

    "He haphazardly grabs his stuff and leaves the room."

    "Despite my pounding heart, I get up and stand next to [k]."

    $ ex = "neutral"

    "She softly smiles at me for a moment before turning to our teacher."

    $ ex = "talk"

    k "You wanted to see me, teach?"

    $ ex = "pensive"

    "Mr. Sanada" "Yeah."

    "Mr. Sanada" "I'll give it to you straight. If you don't get all your grades up soon, you won't be graduating."

    $ ex = "sur-talk"

    k "H-Hmm?"

    $ ex = "sur"

    "Mr. Sanada" "You're close to passing. But right now, you're going to be held back."

    $ ex = "sadbigsigh"

    k "S-Seriously?"

    $ ex = "poutce"

    "[k]'s face drops."

    "I hold her hand and grip it tight."

    $ ex = "pout"

    "She squeezes back."

    "Mr. Sanada" "However, I don't enjoy seeing my students fail."

    $ ex = "pensive"

    "Mr. Sanada" "So I'll have our best student tutor you until you've passed."

    "Mr. Sanada" "Introduce yourself."

    "? ? ?" "Y-Yes!"

    show taro htalk at left with moveinleft

    tar "I-I'm Taro! I've got straight A's in everything and I've tutored others before."

    tar "Let's get along!"

    show taro 

    $ ex = "talk"

    k "Sure. . . "

    k "How close am I to passing, teach?"

    $ ex = "pensive"

    "Mr. Sanada" "Succeed in all of the upcoming tests, and you will be safe."

    $ ex = "talk"

    k "Okay."

    $ ex = "pensive"

    "She looks me in the eyes."

    $ ex = "neutral"

    "But only for a moment, as she turns back and nods her head."

    $ ex = "happytalk"

    k "Let's do it! You better be a good teacher, Taro, or I'll get super pissed!"

    $ ex = "angry"

    show taro talk

    tar "Y-Yes!"

    $ ex = "neutral"

    show taro

    "Mr. Sanada" "Very well. I'll leave it to you to set up a schedule."

    "Mr. Sanada" "That's all. Now hurry on out of here. School's closed."

    hide taro with moveoutleft

    "Taro bows as he quickly leaves. [k] and I grab our own things and leave together hand in hand."

    scene bg school ext day 
    $ ex = "happytalkce"
    show kanade outfit ex at center
    with fade

    k "Ahhh~ Finally free~"

    $ ex = "grin"

    m "Yeah. . . "

    $ ex = "neutral"

    "A whole day of me getting off to my girlfriend being ogled by other men."

    "I can't deny it anymore."

    "It's a massive turn on."

    "I should be jealous, but the only thing I'm feeling is arousal."

    ". . . I wouldn't feel as bad if I didn't think like this during our date."

    m "Haaa. . . "

    $ ex = "talk"

    k "You've been weird for the past couple of days, [m]."

    $ ex = "pensive"

    m "Yeah. . .  I know. . . "

    $ ex = "talk"

    k "Are you okay?"

    $ ex = "pensive"

    m "It's just. . .  Some stuff I'm thinking about."

    m "Don't worry. Let's just head home, now."

    k "Hmmmm. . . "

    m ". . . "

    $ ex = "talk"

    k "Sure."

    $ ex = "sur"
    play sound "ping.mp3"
    "{i}*ring*{/i}"

    k "Hm?"

    $ ex = "talk"

    k "Huh? Oh, it's Anzu."

    $ ex = "neutral"

    "She picks up her phone and answers."

    $ ex = "happytalk"

    k "Anzu? What's up?"

    $ ex = "talk"

    k "Hm? O-Oh, really?"

    $ ex = "happytalk"

    k "Sorry, [m], gimme a sec. "

    $ ex = "neutral"

    m "Sure, take your time."

    hide kanade with moveoutleft

    "[k] walks towards the school gate while talking with Anzu."

    "Probably something personal about Masaya."

    "Another guy."

    play sound "Heartbeat.mp3"

    $ renpy.pause(1)

    "Man, I'm just so confused. . . "

    "What do I-"

    "? ? ?" "Hey."

    "I look behind me and see someone walking out of the school."

    show yuuji doubt with dissolve

    "Yuuji."

    m "H-Hey."

    show yuuji talk

    yu "Did you end up taking her to Superland?"

    show yuuji doubt

    m "Y-Yeah. Thanks for the tickets by the way."

    "He clicks his tongue and shakes his head."

    show yuuji talk

    yu "It's whatever."

    yu "Did she have fun?"

    show yuuji doubt

    m "Y-Yeah. It was a great date."

    "Everyone's so interested in our date that day. . . "

    show yuuji talk

    yu "That so? That's all that matters."

    show yuuji doubt

    m "Hm?"

    hide yuuji with moveoutleft

    "He wouldn't look at me anymore as he walks past me."

    "Then, he eventually stops at the gate, across from [k]."

    "The two of them share a quick glance."

    "She looks surprised for a brief moment before giving him a soft smile."

    "He pauses for a second before nodding and walking away."

    ". . . ?"

    "What was that. . . ?"

    k "Okay, that should work."

    k "Good luck okay?"

    show kanade outfit ex at center with moveinleft

    "[k] walks back to me with an awkward smile."

    $ ex = "talk"

    k "Phew, being a couple manager's tough."

    $ ex = "neutral"

    m "Good work, ma'am."

    $ ex = "happytalkce"

    k "Thank you, sir!"

    $ ex = "grin"

    "She takes my hand."

    $ ex = "happytalk"

    k "Okay, let's finally head home!"

    $ ex = "grin"
    
    stop music fadeout (3)

    "Now that she's next to me, my fantasies start firing off."

    ". . . "

    ". . . Sorry, [k]. It's going to be rough, tonight."

    jump prologuesex2

label prologuesex2:

    if SkipIntro:
        jump prlgconfess

    if _in_replay:
        show screen Replayexit

    scene bg bedroom with fade
    play music melancholy
    show screen centeredbox(_("Night"))
    pause
    hide screen centeredbox

    show p6 dry with dissolve

    k "Aaah, showers are so nice~"

    "[k]'s tits bounce softly as she dries herself off."

    "The water from the shower makes her skin shine."

    "The way she bends over, and her plump ass rises up. . . "

    "The way she stretches her legs. . . "

    "Everything about her is driving me insane."

    k "Alright, done~"

    hide p6 dry
    $ ex = "neutral"
    $ outfit = "basebod"
    show kanade outfit ex at center 
    with dissolve

    "She puts the towel back and looks at me."

    $ ex = "pensive"

    "For a moment, she looks a little concerned."

    $ ex = "smug"

    "But then she puts on a seductive smile."

    $ ex = "smugtalk"

    k "[m]~"

    $ ex = "grin"

    m ". . . "

    m "[k], come here."

    $ ex = "sur-talk"

    k "H-Hm?"

    $ ex = "sur"

    "I can't wait for her to respond."

    $ ex = "kiss"

    "I stand, walk up to her, and kiss her."

    m "[k]. . . "

    $ ex = "sur"

    m "Let's fuck."

    $ ex = "happytalk"

    k "Y-Yeah. . . !"

    play sound "bedshove.mp3"
    hide kanade
    show pinned talk
    with dissolve

    "I grab her and shove her onto my bed. {p}Roughly."

    "[k]'s confused. But it looks like a switch got turned on."

    show pinned mo

    k "Haaa, haaa, haaa. . .  [m]~♡"

    show pinned talk

    m "Why're you so sexy, [k]?"

    show pinned mo

    "I pin her down and kiss her more."

    k "Mmmm~ Nnngh, mmm, mmmmmh"

    k "Mmmf, mmmh, nnh, mm, h-haaa~♡"

    "Saliva drips down her chin."

    show pinned talk

    m "W-What's going on, [m]?"

    "I keep my mouth shut as I grab a condom from the night stand."

    "I quickly rip it open and put it on."

    m "Are you ready, [k]?"

    show pinned talk2

    k "Y-Yeah, give it to me♡"

    "{color=#dd67e6}{i}G-Give it to me! Do what my boyfriend can't!{/i}"

    m "Tsk. . . !"

    hide pinned talk2
    show 9 closedgrit
    with dissolve

    play audio "pen.ogg"

    "I shove my cock straight in." 

    play sound "plap.ogg" loop

    show 9 ecmoan

    k "N-Nnngh, haa, haa, [m], s-shit♡"

    show 9 ecgrit

    "She squeezes. Tightly."

    "Juices overflow from her pussy."

    show 9 moan

    k "[m], h-hold on, haa, haaa, I just. . . "

    "{color=#dd67e6}{i}O-Oh my god, s-stop, I'm cumming~!{/i}"

    m "Fuck. . . !"

    show 9 closedgrit

    "I grit my teeth and pound into her more."

    show 9 moan

    k "Mmmh!!"

    show 9 ecgrit

    k "Nnh, haa, haaa, haa, mmmh, nnngh♡"

    "I slam my hips harder and harder into her."

    show 9 moan

    k "H-Haaa, [m]-"

    "The creaking of my bed gets louder."

    show 9 ecmoan

    k "F-Fuck, haa, nngh, mm, haaaa, haa. . . ♡"

    show 9 ecgrit

    k "Mmh, haa, haaa, aaahn~♡"

    "{color=#dd67e6}{i}You're so good, keep going~{/i}"

    m "[k]. . .  [k]. . . "

    "I mutter her name over and over."

    show 9 moan

    k "[m]~! Ugh, shit, c-cumming~♡♡♡"

    show 9 closedgrit

    "The tightness of her pussy snaps me back to reality for a split second."

    "Enough to keep my composure."

    "[k] trembles in ecstasy, begging me to slow down."

    show 9 ecmoan

    "But the thoughts are already taking over me."

    "Even though I'm fucking my girlfriend. . . "

    "Even if she's clearly loving it. . . "

    show 9 moan

    "The thought of someone else doing this to her is the main drive behind my lust."

    "Countless delusions overwhelm me all at once."

    play audio "Heartbeat.mp3"

    "My classmates, strangers on the street, even the bastards that dared to interrupt our date. . . "

    play audio "Heartbeat.mp3"

    "I want to see her getting fucked by them. I want her to feel good and moan with them."

    show 9 htalk

    k "F-Fuck. . . ! S-Slow down, [m], s-seriously♡♡♡"

    "I want to see her lose herself while she cheats on me."

    show 9 moan

    "I want to see her succumb to other men."

    k "Haa, haaaa, haa, mmmh, nnngh~♡♡♡"

    "I want her to cum over and over again with people other than me."

    "Maybe even {i}more{/i} than me. . . "

    show 9 ecmoan

    k "I-I can't. . . ♡"

    show 9 ecgrit

    k "I need to, mmh, b-breathe for a sec♡♡♡"

    "I hear her, but it's like I'm possessed. "

    show 9 grit

    "If I cum, maybe these thoughts will go away."

    "I just need to stop thinking entirely."

    show 9 halfmoan

    "So I speed up."

    k "~~~~~!!!"

    show 9 halftongue

    k "Aaah, aaahn, aaahn, nnngh, mmh, mmmh, f-fuck, haaa♡♡♡"

    "The sounds we're making are obscene."

    "I hug her tightly as I thrust more and more."

    show 9 htalk

    k "[m], [m], [m]♡♡♡"

    "She can barely move her body."

    "She can only curl her hands up and hug herself."

    show 9 moan

    "Her soft body jiggles as I pour everything I can into fucking her."

    show 9 ecmoan

    "The look on her face is something I rarely see."

    "Soon enough my senses come back."

    show 9 closedmoan

    "[k]'s pussy tightens more and more as I move."

    "The stimulation finally hits me."

    m "[k], I-I'm cumming."

    show 9 moan

    k "Oooh, ooh, aah, aahn, f-finally?"

    show 9 htalk

    k "D-Do it, [m]~ Give me all your cum~♡♡♡"

    "I grit my teeth and brace myself."

    "I breathe as I pump one last time."
    stop sound
    show 9 grit 

    k "Nnnngh~!!! Haaa, haa, haaa. . . ♡"

    show 9 closedgrit with coom

    play audio "coom.ogg"

    "All of my energy leaves my body immediately."

    "I've already released two loads, yet I'm still going."

    show 9 halftongue

    k "♡♡♡"

    "[k] trembles again."

    show 9 halfmoan

    

    "That was. . .  the most I've ever cum in my life."

    "My vision's blurry now."

    m "Haaa. . .  haaa. . . "

    "In a daze, I take my dick out."

    show 9 closedgrit 

    k "Nnngh~!!"

    "Almost as if she didn't want me to go, [k]'s pussy grips onto me."

    "But I finally pull out."

    hide 9 with dissolve

    "I take the full condom off and lie down on my back."

    "It was only once, but I'm already exhausted."

    "I breathe heavily and spread my arms out."

    "Next to me, [k] catches her breath."

    show lying smile with dissolve

    "Soon, she nervously gets closer to me, then cuddles with me."

    "I can feel her sweat against my skin."

    "She's shivering slightly as she lies in my arms."

    m ". . . "

    m "I'm really sorry, [k]. . . "

    m "You kept telling me to slow down, but I. . .  I was just lost."

    show lying talk

    k "N-No, it's okay!"

    show lying htalk

    k "It was really good♡"

    show lying talk

    k "But. . .  Yeah, it was a bit scary. "

    show lying frown

    m ". . . "

    "What am I doing?"

    m "Seriously. I'm sorry."

    show lying talk

    k ". . . It's okay, [m], don't worry."

    show lying smile

    m "Haa. . . "

    "I'm so conflicted."

    "So confused. . . "

    "My head hurts."

    "The desire to love my girlfriend and make her happy. . . "

    "Fighting against my desire to see her cheat on me."

    "Yeah. I can finally admit it."

    "Everything I've felt for a while now. All those dirty thoughts."

    "It's my fetish."

    "I really do want to see her fuck someone else."

    "It'd be so hot. So fucking erotic."

    "It sounds so painful, but it'd be the best thing. . . "

    "But there's no way I can tell her."

    "She'd think I'm fucking weird, wouldn't she."

    show lying frown

    m "Haaa. . . "

    "What do I do. . . ?"

    "Suddenly a chill runs down my spine."

    "I can feel [k]'s gentle breath against my neck."

    "I look down and find her staring at me."

    "I. . .  can't tell how she's feeling."

    m "W-What's up?"

    k ". . . . ."

    "She keeps staring at me."

    "Then she raises her hand and caresses my cheek."

    show lying talk

    k "Look at me, [m]."

    show lying smile

    "My heart jumps."

    "I do as she asks and look into her eyes."

    ". . . "

    "She's worried. And a bit confused."

    "I feel guilty now."

    show lying htalk

    k "L-Look, [m]. I'm seriously happy."

    show lying talk

    k "That date we went on? It'd been so long since we really talked to each other like that."

    show lying htalk

    k "Heck, flirting would be a better word."

    k "I already told you how I felt back then."

    k "And that's true now. {p}But. . . "

    show lying talk

    k "After that, you started acting differently."

    k "More reserved. More. . .  shy?"

    show lying talk2

    k "You couldn't look me in the eyes until today."

    k "I-I don't know if it's my fault, or if it's something else, but. . .  {p}L-Look, what I'm trying to say is. . . "

    show lying htalk

    k "You can talk to me. I'm always here for you if you need me."

    show lying talk

    k "I hate watching you deal with something by yourself. Especially when it looks like you're hurting."

    show lying smile

    ". . . "

    "She's been worrying ever since then. . . "

    stop music fadeout (3)

    "We're the same. We don't like seeing each other suffering."

    ". . . But it's terrifying to admit my secret."

    "It could ruin our relationship."

    "But keeping it to myself and wallowing in my thoughts could be even worse."

    ". . . Should I tell her?"

    $ renpy.end_replay()

    #####make choices

    menu: 
        "{color=#1659f5}Confess":
            $ confidence += 1
            jump prlgconfess
        
        "{color=#bf0000}I can't yet":
            $ lenience += 1
            jump prlgdontconfess