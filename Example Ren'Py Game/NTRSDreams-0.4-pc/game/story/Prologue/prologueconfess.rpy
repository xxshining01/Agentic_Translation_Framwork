label prlgconfess:
    $ confess = True
    if _in_replay:
        show screen Replayexit
    if SkipIntro:
        jump prlgdontconfess

    play music theme

    "...It might be for the best if I do."

    "If I don't get this off my chest soon, it'll do more damage than if I don't."

    "Being confused like this for so long is going to ruin me eventually."

    "Ruin {i}us{/i}."
    
    play audio "HeartbeatMultiple.mp3"

    "..."

    "....."

    "My ears are ringing."

    "My heart's beating so loudly I can barely hear."

    "I've decided now, but..."

    "It's still so hard."

    "The stress and pressure is really getting to me."

    "So badly that I start tearing up."

    stop audio

    show lying surprised

    k "W-Whoa, wait, wait, I'm sorry!"

    k "I didn't mean it! Well, I mean, I did, but I didn't think you'd cry-!"

    show lying sad

    m "N-No. It's fine, [k]..."

    "I kiss her cheek."

    m "I'm really glad you're my girlfriend."

    show lying talk

    k "H-Huh?"

    show lying frown

    m "I just..."

    m "Are you sure you want me to tell you?"

    show lying talk2

    k "As long as you're not breaking up with me, I'm fine with anything."

    show lying frown

    m "..."

    "Dammit, [k], it's those kinds of words that get me going."

    "I shake my head and reassure her."

    m "Don't worry. That will never happen."

    play audio "HeartbeatMultiple.mp3"

    "I take a deep breath."

    "My entire body's cold and rigid."

    "But I need to tell her."

    m "I love you, [k]. You know that, right?"

    show lying talk

    k "Y-Yeah?"

    show lying frown

    m "Ever since we were kids, you've been beside me."

    m "No matter what happened, you were with me."

    m "I'm honestly surprised you'd choose someone like me, but I'm glad."

    m "B-But... But recently..."

    m "Recently I've been having... these {i}fantasies{/i}"

    show lying surprised

    k "Fantasies?"

    m "..."

    if lenience >= 1:

        ##choice
        show lying talk
        k "Oh..."

        k "Does this have to do with what happened after our date?"

        k "When those guys were hitting on me and you were, um, \"late\"?"

        show lying frown

        m "Y-Yeah... It does."

        show lying talk

        k "Okay..."
    
    show lying frown
   
    m "It's been going on for a while. A couple months at least."

    show lying talk

    k "When we started dating?"

    show lying frown

    m "Yeah... "

    m "Do you remember when I asked if you ever cared about how people look at you?"

    show lying talk

    k "Mhm."

    show lying frown

    m "I asked 'cause I... I got jealous of how they looked at you."

    m "But somehow, my jealousy turned into... arousal."

    show lying surprised

    k "H-Huh?"

    m "And after our date, when those guys were hitting on you..."

    m "I got hard."

    m "I imagined... that you smiled at them. And agreed to go with them."

    show lying talk2

    k "...Even though they just wanted to fuck me?"

    show lying frown

    m "It was more. . . It was because of that."

    m "You're always so fun to be around, [k]. You always brighten the room wherever you go."

    m "But when you point that smile to other guys... When you tease them and play with them..."

    m "I get hard."

    m "All of the guys you talk with want to fuck you. And they try to, even though they know we're dating."

    m "And that just makes my thoughts spiral."

    m "Like, what if you actually gave them a chance? What if you... cheat on me and fuck them behind my back?"

    m "And you end up loving it with them more than me."

    show lying talk

    m "Fuck... Just talking about this is making me hard as shit."

    show lying frown

    m "That's why I've been so bothered recently. My delusions have just gotten more intense."

    m "I was imagining it when we were just having sex."

    show lying sad

    m "I-I'm sorry, [k], I really am."

    m "It's wrong of me to think like this, especially with how I acted before we started dating."

    m "But this is how I feel now..."

    m "I... I want to see you have sex with other guys."

    m "It's my fetish. Cucking, netorare... there are other names for it."

    show lying frown

    m "And I... I think I love it."

    show lying surprised

    "....."

    "......."

    "I'm trembling."

    "My breath's heavy."

    "I anxiously look [k] in the eyes."

    "And she's just staring at me, wide-eyed."

    "I fucked up, didn't I..."

    "I ruined everything."

    if lenience >= 1:

        show lying talk

        k "I see. . ."

        k "So that's what you were thinking."

        show lying talk2

        k "Honestly, I. . . I was kinda expecting something like this."

        k "I was thinkin' about stuff that might've been worrying you, but. . ."

        show lying talk

        k "I-I never knew you went that far."

        show lying frown

        k ". . ."

    else:
        show lying surprised

        k "A-Ah."

        show lying talk

        k "S-Sorry. That was just... really surprising."

        k "I-I get it. I think?"

        show lying talk2

        k "Huh... So that's what you were thinking."

        show lying frown

        k "..."

    show lying talk

    k "I guess it's my fault, huh?"

    show lying frown

    m "No."

    m "It's mine. Not yours. I told you guys need to stop thinking with their dicks, but I ended up just like them."

    m "Don't blame yourself."

    show lying talk

    k "O-Okay."

    show lying frown

    k "..."

    "Silence encompasses the room."

    "She hasn't said anything in a couple of minutes, and it's killing me."

    "Eventually, she nods softly and looks up at me."

    show lying talk2

    k "Say it one more time, for me, [m]."

    k "I want to hear it loud and clear."

    show lying talk

    k "Do you love me?"

    show lying frown

    m "Yes. I love you. I love you so much that it hurts."

    show lying htalk

    k "I see."

    show lying smile

    "She nods with her eyes closed."

    "Then she reaches up and kisses me."

    show lying htalk

    k "I... I know that was tough for you."

    k "But thanks for telling me."

    show lying talk

    k "It really means a lot, [m]."

    show lying smile

    m "Yeah..."

    show lying htalk

    k "...Do you feel a little better getting it off your chest?"

    show lying smile

    m "A little bit."

    show lying htalk

    k "O-Okay... Well, it's getting late, right? Let's get some sleep. W-We gotta wake up early, right?"

    show lying grin

    m "Y-Yeah... Good night, [k]."
    
    stop music fadeout (3)

    show lying htalk

    k "Night~ Love you, [m]."

    show lying grin

    $ renpy.pause(1)

    show lying closed

    "In a few minutes, she passes out and starts to snore."

    "And I couldn't close my eyes for the next six hours..."

    jump prlgmastvoyeur


label prlgmastvoyeur:

    
    scene bg bedroom with fade

    show screen centeredbox(_("Next Morning"))
    pause
    hide screen centeredbox

    ". . ."

    "I barely got any sleep."

    "I've been racking my brain the whole night wondering if I did the right thing."

    "Meanwhile [k]'s completely knocked out. Almost like she's telling me what I said wasn't that big of a deal."

    m "Haaa..."

    "I can't think about this right now. We've gotta get ready to go to school."

    m "H-Hey, [k]. Time to get up."

    "...My voice cracked."

    "I shake my head and start tapping [k]s shoulder."

    k "Mmmm~ [m]~~"

    "It took another twenty minutes for her to get up and for us to go to school."
    ##scene cut
    
    scene bg school ext day with fade
    scene bg city street with dissolve
    scene bg street evening with dissolve

    play music nicevibe1

    "School came and passed like normal."

    "It seemed like [k] was a little more mindful of how she acted, but overall nothing eventful happened."

    "We spent the day as usual. [k] seemed to have no problem talking with me. "

    "Just normal conversations like a new funny video she saw or what she wanted for dinner."

    "...And it's scaring me."

    "It really looks like she isn't bothered by what I said last night."

    "Honestly, I think that'd be for the best. "

    "It would mean she's accepted me."

    "But... I dunno, the way she's so casual about this is nervewracking. "

    "Am I overthinking things?"

    stop music fadeout (3)

    "I overthink a lot, and it usually leads to nothing."

    "Which means I'm making this a bigger deal than this is."

    "...RIGHT?"

    "My anxiety isn't going down..."

    scene bg livingroom
    $ ex = "neutral"
    $ outfit = "athome"
    show kanade outfit ex at center
    with fade

    play music theme

    "And before I knew it, [k] and I came back home."

    "Hours passed by, and I cooked up our dinner."

    show kanade at pop

    $ ex = "happytalkce"

    "[k] ate happily, chatting away."

    $ ex = "grin"

    "And I'm sitting here sweating my ass off..."

    "How do I broach the topic?"
    $ ex = "neutral"

    "Should I just ask straight out...?"

    "I..."

    "{i}Klink{/i}"

    m "H-Hm?"

    $ ex = "happytalk"

    k "Thanks for dinner, [m]~ It was great!"

    $ ex = "neutral"

    m "Y-Yeah, you're welcome."

    m "..."

    m "Um... [k]-"

    $ ex = "talk"

    k "Oh! Sorry, I can't stick around tonight. I gotta do some studying tonight. I've been slacking."

    $ ex = "neutral"

    m "...?"

    m "Okay... That sounds good."

    $ ex = "happytalkce"

    k "Yeah~ Really sorry. I know we usually sleep in your room, but I gotta focus this time around, ahaha..."

    $ ex = "neutral"

    m "S-Sure. Do your best."

    $ ex = "happytalk"

    k "Yeah!"

    $ ex = "kiss"

    hide kanade with dissolve

    "She kisses my cheek, waves goodbye, and exits my house."

    "..."

    "Why am I relieved that she isn't here anymore?"

    "Dammit."

    "I shouldn't be happy."

    "I'm still a huge coward..."

    m "Haaa....."

    "I gotta figure this out..."

    "But I should finish up the dishes."

    "And should probably shower and get ready to sleep..."

    "A lot to do today."

    scene bg bedroom with fade

    "After finishing up a bunch of chores and my own homework, I got into my bed, ready to sleep."

    "..."

    "I must've been lying in bed for hours now."

    "I can't sleep."

    "There's so much crap running in my head..."

    "Ugh."

    "What's [k] up to now?"

    "Is she sleeping?"

    "..."

    "Wouldn't hurt to text her, I guess."

    "I reach out for my phone-"

    k "Haaa...♡"

    play audio "Heartbeat.mp3"

    m "..."

    k "N-Nnngh~♡"

    play audio "HeartbeatMultiple.mp3"

    m "..."

    m "....."

    m "...[k]?"

    "Is she. . . moaning?"

    "Our houses are right next to each other. Close enough that we can reach out and hold each other's hands through out windows."

    "So being able to hear her isn't too weird."

    "But... why is she moaning?"

    "My mind starts racing and I can't help thinking about things I shouldn't."

    "What if she's. . . cheating on me?"

    "Like she lied and went behind my back because she knows I like that now..."

    "And she finally has free reign to do what she's always wanted."

    "......"

    "Why do I even think like this..."

    "She could just be masturbating or something."

    "But I don't know for sure...!"

    "FUCK!"

    "My dick's as hard as it can be now."

    "God dammit, I can't take it."

    "I need to see what she's doing..."

    "I grab my curtain and slowly... gently... pull it to the side."

    "I can tell that her curtain's open, too, even from this small gap."

    "And then..."

    "I see..."

    "[k]..."

    "By herself."

    show 10 mast with dissolve

    "Masturbating..."

    k "Haa... Haa... Haaa...♡"

    show 10 masts

    k "[m]♡"

    "!!!"

    "Did she see me?"

    "I-I mean, I can't help it."

    "She has her window and curtains open."

    "It's like she wants me to see this."

    show 10 mast 

    k "Nnngh, mmmm, haaa...♡"

    "..."

    "She's focused entirely on herself."

    "She rubs her pussy, circling the lips. "

    "Then she starts fingering herself."

    show 10 masts

    k "Nngh~, fuck, haaa..."

    "I can't see very well, but I can tell she's having a lot of fun."

    "I whip my cock out and start jacking off."

    show 10 mast

    k "Haaa, haa, haaa..."

    "[k] told me she wanted to be alone. And now she's masturbating."

    "Shit..."

    k "Haaa, nnngh, mmm, haa, haa♡♡♡"

    "She arches her back and speeds up."

    "Her moans get louder and louder before she shuts her eyes and trembles."

    show 10 ce with coom

    play audio "coom.ogg"

    k "N-NNnnghh~!!!♡♡♡"

    "We came together."

    "She spreads her arms out and breathes heavily."

    hide 10 with dissolve

    "After a few moments, her breathing steadies, and she stops moving."

    "Huh? Looks like she fell asleep."

    "Damn..."

    "That was hot."

    "My dick gets hard again as I just stare at [k]."

    "..."

    "And again, my thoughts wander to my cuck fantasies."

    "I spent the whole night jacking off to my girlfriend until I passed out."

    $ renpy.end_replay()

    jump prlgcontinue