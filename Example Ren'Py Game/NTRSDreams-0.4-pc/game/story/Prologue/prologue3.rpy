label prologue3: 
    $ outfit = "athome"
    $ ex = "neutral"
    scene bg bedroom with fade
    show screen centeredbox(_("Saturday Morning"))
    pause
    hide screen centeredbox
    show kanade outfit ex at center with dissolve

    

    "The both of us started getting ready for our date when [k] suddenly got my attention."
    
    $ ex = "happytalk"

    k "Oh, right, [m]! Sorry, I need to tell you something."

    $ ex = "neutral"

    m "Hm? What is it?"

    $ ex = "happytalk"

    k "I told you I got a new outfit, right?"

    $ ex = "happytalkce"

    k "Since this is a special occassion, I want to surprise you!"

    $ ex = "happytalk"

    k "So how about this?"

    k "We should go to Superland seperately and meet up there."

    k "Would that be okay?"

    $ ex = "grin"

    m "Huh. . ."

    "That. . . does sound fun."

    $ ex = "neutral"

    m "Sure! That sounds like a good idea."

    $ ex = "grince"

    m "I mean, we're always together, right? So we never actually meet up outside the house."

    m "So honestly, that does sound exciting."

    $ ex = "happytalkce"

    k "Right?! You got it!"

    $ ex = "happytalk"

    k "Thanks!"

    k "What time should we meet up?"

    $ ex = "grin"

    m "Hmm, the park opens at 11AM, so let's meet at 10:30. That okay with you?"

    $ ex = "happytalkce"

    k "Of course! Okay. 10:30 it is. Don't be late!"

    $ ex = "grin"

    m "Heh, I should say that to you. Be careful, [k]."

    $ ex = "happytalk"

    k "Okay~ I'll be fine. Make sure you don't get lost, too, silly."

    $ ex = "grin"

    m "You got it."

    $ ex = "happytalkce"

    k "See you later, then?"

    $ ex = "neutral"

    m "Yup! Look forward to it!"

    hide kanade with dissolve

    "With that, [k] leaves my house and heads back to hers."

    ". . ."

    "Might as well head there early."

####

    scene bg pond with fade
    play music vibe2
    centered "{color=#000000}Outside the Amusement Park{p}11:30AM" 

    

    "I. . . Somehow ended up late. . ."

    "The train station was super confusing."

    "And not only that, the walk here was a downright labyrinth."

    "I can't believe it took me so long to get here. . ."

    "I texted [k] that I'd be late but she hasn't responded."

    "But she isn't here either."

    "She can't be in the park because I have the tickets."

    ". . ."

    "Shit. Did something happen to her?"

    "I reach for my phone."

    "And-"

    k "Heeeey~! [m]~~~!"

    show late wave htalk with fastdissolve

    $ renpy.pause(0.5)
    
    show late wave

    play audio "Heartbeat.mp3"

    "I look up and see [k] sprinting towards me from the other side of the street." 

    "And her. . . outfit."

    hide late wave
    show date lean grin
    with dissolve

    "Once she gets in front of me, she leans forward with a massive smile on her face."

    show date lean htalk 

    k "H-Haa, s-sorry I didn't respond. "

    show date lean htalk closed

    k "I took way longer to get ready than I thought, hehe."

    show date lean htalk 

    k "Not to mention the train delay! Ugh!"

    k "Did I make you wait?"

    m "N-No, actually. I just got here, too."

    show date lean grin

    "[k] grins at me."

    k "Sooo~ "

    $ outfit = "date"
    $ ex = "happytalk"

    hide date lean grin
    show kanade outfit ex at center
    with dissolve

    k "What do you think?"

    $ ex = "grin"

    m "Y-Yeah, um. . ."

    m "You look really good, [k]. . ."

    m "I-It's kinda hard to look at you, honestly."

    "She stands like she normally does, but it just feels. . . different now."

    "It's simple. I almost can't really see what she finds so cute about it."

    "But it just. . . is."

    "The frills on her top changes her entire vibe."

    "And. . . Yeah, it's a little indecent."

    m "Um, don't you think you're exposing too much, though?"

    $ ex = "talk"

    k "Hm, do you think?"

    k "I was a little conscious of it when I picked it, but it's not too different from everything else I wear."

    k ". . .Do you like it?"

    $ ex = "pensive"

    m "Don't get me wrong. I love it. You look {i}really{/i} good in it."

    $ ex = "neutral"

    m "I'm just. . . Worried about other guys."

    $ outfit = "date_hold"
    $ ex = "grince"

    "She grins at me again and takes my hand."

    $ ex = "happytalk"

    k "Don't worry about them!"

    $ ex = "happytalkce"

    k "Pretend like they don't exist."

    $ ex = "happytalk"

    k "'Cause it's just you and me today."

    $ ex = "happytalkce"

    play audio "Heartbeat.mp3"

    k "As long as you love it, I don't care what anyone else thinks."

    k "So let's just have fun, okay? Just the two of us."

    m ". . ."

    "Everytime I see her smile, my heart melts."

    m "Y-Yeah. Let's do it."

    $ ex = "kiss"

    "I tighten my hold on her hand and kiss her."

    m "You look really cute, [k]."

    $ ex = "sur-mo"

    k "W-Waa, u-um. . ."

    $ ex = "happytalkce"

    k "T-Thank you. . .♡ ♡ ♡"

    $ ex = "grince"

    "She fans her face for a bit."

    "Heh, I didn't think she'd get so flustered at that."

    m "You ready?"

    $ ex = "happytalk"

    k "Y-Yeah. Let's go!"

    $ ex = "grin"

    $ outfit = "date"

    show kanade at right with shortmove

    "We walk past a group of people outside."

    "Bystander" ". . .Hey, man."

    stop music fadeout(5)

    "Bystander's Friend" ". . .Yeah."

    "We walk up to the ticketer and I show her the QR code."

    "Park Ticketer" "Welcome! Enjoy your time at Superland!"

    scene bg amusement 
    show kanade outfit ex at center
    with fade

    play music vibe1 

    $ ex = "happytalkce"

    "As we walk in, a brilliant smile shows on [k]'s face."

    "A roller coaster in the distance reaches its peak, and we hear the people scream as it roars down."

    $ ex = "talk"

    "A carousel to our right shines brightly, with carnival music blaring as children laugh on the ride."

    $ ex = "grince"

    "People huddled in groups cheer as mascots walk nearby and wave at them."

    $ ex = "happytalk"

    k "W-Wow~! I can't believe we're actually here."

    "She starts tapping her feet as she takes in the attractions around us."

    $ ex = "happytalkce"

    k "W-What should we start with, [m]? M-Maybe the ferris wheel?"

    m "Really? Right away?"

    $ ex = "confidenttalk"

    k "Look! I can't help it!"

    $ ex = "happytalk"
    
    extend " How about we just take a look?"

    $ ex = "grin"

    "I can't say no after seeing the excitement in her eyes."

    "I mean, this is exactly why I wanted to bring her anyways."

    m "Sure thing. Let's go."

    "I reach out and grab her hand."

    $ outfit = "date_hold"
    $ ex = "sur-talk"

    k "O-Oh!"

    $ ex = "sur"

    m "What?"

    $ ex = "calm"

    "She just smiles at me."

    $ ex = "calmtalk"

    k "Nothing~"

    $ ex = "grince"

    "I don't get it. We've had sex, so why's she embarrassed? But if I can still get a reaction like that out of her, why am I complaining?"

    scene bg amusement 
    $ outfit = "date"
    show kanade outfit ex at center
    with fade

    "We pass by all sorts of things: Attractions, food stands, merch shops, and a lot of groups of people, but nothing mattered."

    $ ex = "neutral"

    "[k]'s attention was all focused on the ferris wheel."

    "I noticed a couple of people glancing, and even staring, at us, but I ignored them."

    $ ex = "grince"

    "Not while [k] was looking so happy."

    "Soon enough, we finally made it. {p}Only to see that there was a gigantic line to get on."

    $ ex = "poutmo"

    k "Aww, that looks super long. I wanted to ride it while it's still bright out."

    $ ex = "pout"

    m "Hey, lighten up. We can just come again later. Going on while the sun is setting might be a better view, don't you think?"

    $ ex = "sur-talk"

    k "Gasp!! True!!! You're a genius, [m]!"

    $ ex = "sur"

    m "Alright, alright, shut up."

    $ ex = "grince"

    "[k] giggles and hugs me tightly. {p}I hope she doesn't hear how fast my heart is going."

    $ ex = "grin"

    "Then, a woman wearing the park's uniform approaches us with an awkward smile."

    $ ex = "neutral"

    "Park Attendant" "Sorry for the line. It's our most popular attraction, after all."

    $ ex = "happytalk"

    k "Don't worry about it! We'll come by later."

    $ ex = "neutral"

    m "Right."

    "Park Attendant" "If you'd like, you can set up a reservation for when the line dies down."

    $ ex = "talk"

    k "Huh? Really?"

    $ ex = "neutral"

    "Park Attendant" "Yeah. Take this button. When it lights up, you can bring it and skip the line!"

    $ ex = "sur"

    m "Whoa, seriously? You're not gonna charge us for this, right?"

    "She grins and winks at us."

    "Park Attendant" "You guys are cute. It's on the house, so don't worry about it."

    $ ex = "happytalk"

    k "W-Wow, okay! Thanks! !"

    $ ex = "grin"

    m "Seriously, thanks."

    "Park Attendant" "All I ask is that you have fun, okay?"

    "She wanders off, most likely trying to find another couple like us to talk to."

    $ ex = "happytalkce"

    k "That's super nice of her!"

    $ ex = "neutral"

    m "Right. {p}Well, we've got time now. So what should we do?"

    $ ex = "happytalk"

    k "I'll leave that to you, sir! Let's have fun!"

    $ ex = "grin"

    m "Alright. Now then. . ."

    window hide

    $ ParkChoices = []
    menu destination:
        set ParkChoices

        "Get some food":
            jump HotDog

        "Walk around a bit":
            jump MascotPic

        "Go to the horror attraction":
            jump HorrorAtr
        
        "Let's rest a bit. . ." if len(ParkChoices) >=3:
            
            jump ContinuePark

### Amusement Park Choices in another file: amusementparkprologuechoices.rpy
### Return

label ContinuePark:
    if SkipIntro:
        jump park3

    if _in_replay:
        show screen Replayexit
    
    stop music fadeout (3)

    scene bg amusement eve
    show kanade outfit ex at center
    with fade
    play music nicevibe1 
    $ ex = "neutral"
    
    m "Phew. . ."

    $ ex = "grin"
    
    
    "We've been walking around and doing stuff for a few hours now."

    $ ex = "pensive"

    "[k]'s all bright and shining, but. . . I'm feeling a bit tired."

    "But it's her day today. So I don't want to be a downer."

    m "Hey, [k], let's-{nw}"

    $ ex = "happytalk"

    k "Let's take a break!"

    $ ex = "happytalkce"

    k "Ooh! I see an ice cream stand. I could use one of those."

    $ ex = "grin"
    $ outfit = "date_hold"

    "[k] spins around and takes my hand."

    $ ex = "happytalk"

    k "C'mon!"

    $ ex = "grin"

    ". . ."

    "She must've seen through me."

    "Man. . . I can't beat her."

    m "Sure."

    $ outfit = "date"

    "So we ended up lining up. [k] paid for both ice creams with her own money."

    hide kanade
    show ice grin
    with dissolve

    "I'll have to pay her back for those later."

    show ice htalk

    k "Mmmm~ So gooood~!"

    show ice grin

    m "How's it been so far, [k]?"

    show ice htalk

    k "Really fun!"

    k "It's been a long time since we've done something like this, huh?"

    show ice grin

    m "Yeah."

    "[k] and I are always together."

    "Every day's fun with her, but new experiences like this just makes our relationship so much stronger."

    m "The sun's going down, soon."

    m "I wonder if that reservation was an actual thing."

    show ice htalk

    k "I'd hope so. "
    
    show ice htalkce 
    
    extend "I really wanna ride it with you♡"

    m "[k]. . ."

    "{i}*beep*{/i}"

    hide ice 
    $ ex = "neutral"
    show kanade outfit ex at center 
    with dissolve

    "The button in my wallet suddenly starts beeping."

    m "Huh, what a coincidence."

    $ ex = "talk"

    k "Is that it?"

    $ ex = "neutral"

    "I take it out to see it flashing."

    m "Looks like it."

    "[k] grabs my hand."

    $ ex = "happytalkce"
    $ outfit = "date_hold"

    k "Let's go then!!!"

    m "O-Okay. . .!"

    scene bg amusement eve
    $ ex = "neutral"
    $ outfit = "date"
    show kanade outfit ex at center
    with fade

    stop music fadeout(1)

    "Park Attendant" "I'm glad you two could get your chance! "

    "Park Attendant" "You're the last ones up for the reservation."

    $ ex = "happytalk"

    k "R-Really? Wow!"

    $ ex = "grin"

    "Park Attendant" "Yup! Are you ready?"

    $ ex = "happytalkce"

    k "Yeah!"

    "Park Attendant" "Alright, here's your carriage. Enjoy the ride!"

    scene black
    show ferris smile
    with fade

    play music sweet

    "The two of us were silent as the carriage slowly took us up."

    "We were tired."

    "My legs were killing me, and [k] seemed a little sluggish."

    "But it wasn't awkward."

    "The silence between us felt natural. {p}It was. . . comforting."

    "The sight of the ground disappearing and the horizon coming into view took all of our attention. {p}It was like [k] and I were really the only ones left in the world."

    "Unconsciously I take [k]'s hand."

    show ferris flust

    k "Eep!"

    show ferris flustmc

    "Hm? Again?"

    "I turn and look her in the eyes. . ."

    "[k]'s staring at me, mouth open, and her face completely red."

    show ferris flustsmalltalk

    k "A-Ah, sorry. I didn't mean to."

    k "It just surprised me."

    show ferris flustmc

    m "Isn't it normal for us to do this?"

    show ferris surmo lookaway

    k "Y-Yeah, but. . ."

    k "It's the atmosphere. It's. . . a lot more intimate than I thought."

    m ". . .We've had sex, [k]. We can't get closer than that."

    show ferris surmo closed

    k "I-I know, but this is different!"

    show ferris surmo lookaway

    k "It's just. . . Nnnn~ Don't look at me."

    ". . .She is {i}seriously{/i} cute right now."

    show ferris flust

    k "My heart's going really fast right now."

    k "I-I almost can't think straight."

    show ferris flustmc

    m "Wait, are you okay?"

    show ferris surmo lookaway

    k "Nnnh~ H-Hold on, [m] stop talking. "

    m "???"

    show ferris flustsmalltalk

    k "Ahh, shit, how do I put this."

    show ferris surmo lookaway

    k "It's like. . . my [m] meter's breaking and overflowing right now, okay?"

    show ferris surmo

    k "I might pass out of happiness at this rate."
    
    show ferris flustmc

    m "O-Oh, uh. . . Okay."
    show ferris flustsmalltalk
    k "Just gimme a minute. . . I-I need to catch my breath."

    show ferris breath

    "I simply nod at her."

    "Seeing the way she's trembling and feeling how hot her hand means she's telling the truth."

    ". . ."

    "I'm a lucky man."

    "Way too lucky."

    "[k] takes a few deep breaths."

    "Her temperature goes down, and her shivering stops."

    show ferris flustsmalltalk

    k "O-Okay. . ."

    show ferris htalk

    k "Phew. . . Jeez."

    k "What's wrong with me. . ."

    "She starts fanning herself."

    show ferris smile

    m "Did you have fun today?"

    show ferris mc

    k ". . ."

    show ferris smile

    extend "A lot of fun."

    show ferris htalk

    k "Too much fun."

    k "I'm a really lucky girl to have a boyfriend like you, [m]~"

    show ferris smile

    m ". . ."

    show ferris mc

    "Despite her saying that, her smile fades. "

    "She then looks me straight in the eyes. Completely serious."

    show ferris smalltalk

    k "Can you be honest with me?"

    show ferris mc

    m "Always."

    show ferris smalltalk

    k "Why. . . Why exactly did we come here today?"

    show ferris mc

    "A fair question."

    show ferris smalltalk

    k "I mean, I'm grateful. Don't get me wrong."

    k "I really loved being with you today."

    k "I mean, I do every day. But today really did feel special."

    k "So, I was just. . . wondering what the occassion was."

    show ferris mc

    ". . ."

    "Shit, now I'm getting nervous."

    "Why?! After this entire day I'm feeling nervous about telling her how much I love her?!"

    "Calm down. Calm down."

    "After taking a few breaths myself, I nod."

    m "[k]. Remember tha conversation we had a couple days ago? About uh. . . having raw sex?"

    show ferris surmo

    k "O-Oh. Y-Yeah?"

    show ferris mc

    m "Honestly I. . . I had a really weird nightmare that night. "

    m "It had me confused. {p}And pretty scared."

    m "But. . . when I woke up, you were there next to me."

    m "Even I got surprised by how relieved I felt. {p}You were still acting dumb and making jokes, but I knew you were worried."

    m "I pushed you down and wanted to fuck you immediately. {p}But you were insistent on not doing it without a condom."

    show ferris smalltalk

    k "Y-Yeah."

    show ferris mc

    m "If you didn't want to do it without them, then that's fine with me."
    
    m "I only want to do things you want to."

    m "But when you told me your reason I. . ."

    m "I don't know. That made me happy. " 
    
    show ferris flustmc

    extend "{i}Really{/i} happy."

    m "It made me know for sure that you're special to me."

    m "And that made realize I've never actually done anything special for you."

    m "So I decided to do this. {p}I wanted to pay you back for how much joy you've brought in my life."

    m "I-I realize that sounds really serious, but it's what I feel."

    m "I just. . . I really love you, [k]."

    play sound "Heartbeat.mp3"

    "My heart is beating so loudly. . . My throat's gone dry. . ."

    "But this was the truth. And it felt amazing to tell her that."

    "Then, [k] grasps my hand tightly."

    show ferris flustmccry

    "And she starts crying."

    m "[k]-{nw}"

    show ferris crymo

    k "T-That's not fair!"

    k "H-hold on. . . {p}I-I need to breathe."

    show ferris crymo closed 2

    k "{i}*sniff*{/i}"

    k "Ahh, dammit!"

    "She grips me tightly and starts tapping it against our seat."

    show ferris crymo closed

    k "Why do you have to be so sweet, [m]?"

    show ferris crymo

    k "You're always doing this! {p}You're always going out of your way to help me. "

    k "You drop everything to be with me and make sure I'm happy."

    k "Everything you do is always for me."

    k "I-I love it, but sometimes I get frustrated."

    k "Like, am I ever stepping up for you? Or am I ever doing the same things as you?"

    k "It scares me that I can't ever repay you. . ."

    k "E-Even worse, it feels like you never do things for yourself!"

    show ferris flustmccry

    "Well, that's true."

    show ferris crymo

    k "I get worried sometimes that you might get tired of me."

    k "But at the same time. . ."

    k "It does make me {i}really{/i} happy."

    k "I love you, [m]. So much that I can't imagine my life without you."

    k "So if you do something like this I. . . I don't know what to think."

    "She wipes her tears."

    show ferris breath

    "Then kisses me."

    show ferris flustmc

    k "Something like this is the only thing I can think of."

    k "Ahh, I don't know! Mm~"

    show ferris breath

    "She kisses me again."

    show ferris flustsmalltalk

    k "You think you have to pay me back, but that's just not true."

    k "I treasure everything we do together."

    k "You already give me everything by being with me."

    k "Honestly, it's {i}me{/i} that needs to pay you back."

    show ferris htalk

    k "And I'll do that someday."

    show ferris flustsmalltalk

    k "But for now. . ."

    "She leans her head on my shoulder."

    k "I'll just be grateful for what you did for me today."

    k "I love you, [m]."

    show ferris htalk

    m ". . .I love you, too."

    show ferris smile

    k "Hehe~"

    show ferris htalk

    k "Y'know, it almost sounded like you were going to propose to me."

    show ferris smile

    m "It did, didn't it?"

    m "I'll remember this for when I ask you to marry me, then."

    "I feel her temperature go up, but she doesn't say anything."

    "She just nuzzles her head against my neck."

    "The two of us enjoyed the remainder of the ride under the glow of the setting sun."

    $ renpy.end_replay()

    jump park2

    ###next scene

label park2:

    scene bg amusement eve
    show kanade outfit ex at center
    with fade

    "The door opened, and the two of us got out of the gondola."

    k "Ahhh, that was so nice~"

    $ ex = "happytalk"

    k "You smooth-talker, [m]~ How're you so good at this?"

    $ ex = "smugtalk"

    k "You didn't have another girl teach you how to do that, did you?"

    $ ex = "grin"

    show kanade at pop

    "She pokes at me playfully."

    ". . .But hearing that tugged at my heart."

    "Honestly, I've been doing my best to ignore my. . . desires all day, but. . ."

    "Male Passerby" "Damn, dude."

    play audio "Heartbeat.mp3"

    "Male Passerby 2" "{i}*whistle*{/i}"

    $ ex = "sideeye"

    play audio "Heartbeat.mp3"

    "That wasn't all. {p}The other guys staring at her wherever we went were finally getting to me now, as well. . ."

    $ ex = "neutral"

    "I feel like [k] and I've gotten closer, but because of that. . ."

    "This weird feeling I've had is getting worse."

    $ ex = "talk"

    k "[m]?"

    $ ex = "neutral"

    m "S-Sorry, what was it?"

    $ ex = "sur-mo"

    k "{i}*Gasp*{/i} Did you actually have a girlfriend before me?"

    $ ex = "sur"

    m "N-No, I didn't. This is just how I'm used to dealing with you."
    $ ex = "happytalkce"
    show kanade at pop

    k "Boo, you make it sound like I'm a troublemaker."

    $ ex = "neutral"

    k ". . . {w=1}"

    $ ex = "angrytalksmall"

    extend "Oh hush."
    
    $ ex = "happytalkce"

    k "Oh man, honestly, my hands are super sweaty after that."

    $ ex = "happytalk"

    k "Let's drop by the restroom before we go home, okay?"

    $ ex = "neutral"

    m "Sure. We have some time to rest, too. "

    scene bg amusement eve with fade

    "We ended up hurrying over to the bathroom. {p}[k] went in first, so I'm waiting for her outside."

    "Whew, it's pretty chilly now that the sun's gone down."

    "After a couple minutes, [k] walks out with a refreshed face."

    $ ex = "happytalkce"

    show kanade outfit ex at center with moveinright

    k "Ahhhh~ No more sticky hands~"

    $ ex = "grince"

    m "All done?"

    $ ex = "happytalk"

    k "Yup! What about you? You need to go?"

    $ ex = "grin"

    m "I probably should just in case."

    m "Hold on a sec, okay?"

    $ ex = "happytalkce"

    k "Don't take too long!"

    $ ex = "neutral"

    "I look at her for a little bit more, worrying about my feelings earlier."

    "She just tilts her head cutely, wondering what I'm doing."

    "I sigh and shake my head."
    stop music fadeout(5)
    "I pass by a couple of guys and walk into the bathroom."

    "However, I failed to notice the grins on their faces. . ."

    

    scene bg bathroomint with fade

    m "Haaaa. . ."

    "Man I'm seriously tired. {p}The park was way bigger than I thought."

    "And I'm more emotionally drained than anything else."

    "Getting that off my chest sucked all the energy out of me."

    "I'm kinda light-headed. . ."

    "{i}*sigh*{/i}"

    "I shouldn't make her wait too long. {p}The sooner we get home, the sooner we can relax."

    ". . ."

    "Yeah."

    "Let's do that."

    "I clean myself up, wash my hands and walk out of the restroom."

    jump park3

##scene change
label park3:
    if SkipIntro:
        jump prologue4

    if _in_replay:
        show screen Replayexit

    scene bg amusement eve with fade

    m "[k]-"

    k "Aw, thanks~"

    "Man in Tanktop" "Nah, seriously. You're gorgeous babe."

    show surrounded 1 with dissolve
    
    play audio "Heartbeat.mp3"

    $ renpy.pause(2)

    play audio "Heartbeat.mp3"

    $ renpy.pause(1)

    play music flutter

    "Man in Black Shirt" "For real, why don't we head somewhere more private?"

    "Man in Black Shirt" "I bet we could have a lot of fun♡"

    scene bg amusement eve 
    show surrounded 2
    with flash

    k "Oh? Sure~ My boyfriend's not here right now."

    k "Make it quick, okay~"

    show surrounded threesome with flash

    play sound "plap.ogg" loop

    k "Mmm~, f-fuck, haa, haaa, haaa~"

    k "O-Oh my god, y-you guys are so good, nngh, mmmf, haa, haaa♡♡♡"

    "Man in Tanktop" "You're tight as fuck."

    "Man in Black Shirt" "Ahh, fuck, her mouth's so good."

    "Man in Black Shirt" "You're a fuckin' slut, aren't you?"

    k "Mmmh, mm, w-what if I am? Will you do me more?"

    "Man in Tanktop" "Fuck yeah, I think we scored, dude."

    "Man in Black Shirt" "You're so fuckin', hot. C'mon~!"

    k "A-Ahh, s-shit! Nngh, mmh, aah, aaahn~!"

    stop sound

    show surrounded 4 with flash

    k "Sorry, what was that?"

    show surrounded 1

    "Man in Black Shirt" "All I'm sayin' is that we should hang out. It'd be fun~"

    show surrounded 2

    "H-Huh. . .?"

    "W-What was I. . ."

    "Why did I imagine that. . . {p}Why am I turned on. . .?!"

    "Man in Black Shirt" "We saw you earlier. "
    show surrounded 5
    extend "Why don't you let that loser head home by himself."

    "Man in Tanktop" "He probably just hired you for a quick fuck anyways."

    "Man in Tanktop" "We're way better than him."

    show surrounded 4

    k "Ahh, I see. That's your angle."

    show surrounded 5-6

    k "You two can leave now."

    k "I'm not interested."

    show surrounded 5-5

    ". . ."

    "Shit. Wake up."

    "[k]'s being harassed."

    menu:
        "{color=#1659f5}I need to help her now":
            jump ChooseHelp
        
        "{color=#bf0000}. . .Why can't I move yet?":
            jump ChooseNoHelp

label ChooseHelp:

    $ confidence += 1
    
    "Despite my exhaustion, I grit my teeth."

    m "Hey, who the fuck are you guys?"

    $ ex = "angry"

    hide surrounded
    show tanktop angry at lef
    show blackshirt angry at left
    show kanade outfit ex at right
    with dissolve

    "Man in Tanktop" "Huh? The hell you say to me?"

    "Man in Black Shirt" "Ah, shit. It's the boyfriend."

    $ ex = "happytalk"

    m "Okay, so you know I'm her boyfriend. "

    $ ex = "grin"

    m "Then get away from her."

    $ ex = "grince"

    "[k] grins as she pushes her way past the two men and stands next to me."

    $ ex = "happytalk"

    k "Shoo. Good luck on your next fuck."

    $ ex = "neutral"

    $ renpy.pause(1)

    "Man in Black Shirt" ". . .Let's try next time, dude. No point in fighting now."

    "Man in Tanktop" "Tsk. . . What a fuckin' waste."

    hide tanktop angry 
    hide blackshirt angry 
    with moveoutleft

    "The two of them glare at me one last time before walking away."

    show kanade at center with shortmove

    ". . ."

    $ ex = "happytalk"

    k "[m]-"

    hide kanade
    show hold surprise
    with dissolve

    k "W-Whoa!"

    "I take her hand and start pulling her with me towards the exit."

    show hold grin

    "She looks surprised for a moment, before she smiles."

    k "Thanks for helping, [m]~"

    m ". . .Of course."

    m "Honestly, I know you could've handled those guys."

    show hold smile

    k "I could've. But I love it when you do stuff like that~"

    m ". . ."

    "But I hesitated for a second."

    "And I. . ."

    "I had that delusion."

    "I grip her tightly."

    show hold grin

    k "Okay, let's head home! And let's have a lot of fun when we get back, too!"

    m ". . ."

    m "Right."

    m "Let's do that."

    "Our date ended on a happy note."

    "But I wanted to leave on {i}just{/i} that."

    "Not also. . . filled with this gross desire."

    "Shit. . ."

    "I'm sorry, [k]. . ."

    "After a long ride home, the both of us ended up way too tired to do anything, so we just slept in each other's arms."

    $ renpy.end_replay()

    jump prologue4

################################################################ChoiceSeparation

label ChooseNoHelp:

    $ lenience += 1

    "I. . . I can't move yet."

    "My body's not responding."

    "I want to help her immediately but my body just won't listen."

    "Except one part of me. . ."

    "What the fuck. . ."

    "I can't. . ."
    show surrounded 5-6
    k "Aren't you listening? "

    show surrounded 5-5

    "I helplessly look up and see [k] glaring at the men."

    show surrounded 5-6

    k "I said leave. I'm not interested."

    show surrounded 5-5

    "Man in Tanktop" "Hmm, nah. Your boyfriend's still not here, so let's keep talking."

    "Man in Black Shirt" "Yeah. Honestly, you're way too hot to pass up on. "

    k "Tsk. . ."

    "She starts walking away from them when-"

    show surrounded 6

    "The man in the tanktop grabs her arm."

    k "What the hell do you think you're doing?"

    "Man in Tanktop" "C'mon, don't leave yet. We're serious about you, y'know?"

    "Man in Black Shirt" "Hey, let's just chill out first. We don't have to fuck yet."

    k "Ugh. At least you're blatantly saying it."

    k "But. . ."

    show surrounded 7

    k "I told you to get lost and fuck off!"

    k "I told you I'm not interested!"

    show surrounded 8

    k "So let go of my arm, or I'll start fighting back."

    show surrounded 9

    "Man in Tanktop" "Hah, a girl like you fighting us?"

    "Man in Tanktop" "Don't kid yourself. "

    "Man in Tanktop" "Don't do something you'll regret, you fuckin' bitch."

    "Man in Black Shirt" "Hey, let's just drag her. No more fucking around."

    menu:
        "Help her {i}now{/i}":

            "Fuck, it's gone too far."

            "I won't let them hurt [k]."

            "Despite my exhaustion, I grit my teeth."

            "I get up and look as confident as possible."

            "And I walk towards them."

            m "Hey, who the fuck are you guys?"

            hide surrounded

            "Surprised, the guy in the tanktop lets go of [k]'s arm."

            $ ex = "angry"

            hide surrounded
            show tanktop angry at lef
            show blackshirt angry at left
            show kanade outfit ex at right
            with dissolve

            "Man in Tanktop" "Huh? The hell you say to me?"

            "Man in Black Shirt" "Ah, shit. It's the boyfriend."

            $ ex = "happytalk"

            m "Oh, wow, so you know I'm her boyfriend."

            $ ex = "grince"

            m "Then get away from her {i}now{/i}."

            $ ex = "grin"

            "[k] grins as she quickly pushes her way past the two men and stands next to me."

            $ ex = "happytalk"

            k "You heard him. Get out of here."

            $ ex = "neutral"

            $ renpy.pause(1)

            "Man in Black Shirt" ". . .Let's try next time, dude. No point in fighting now."

            "Man in Tanktop" "Tsk. . . What a fuckin' waste."

            hide tanktop angry 
            hide blackshirt angry 
            with moveoutleft

            "The two of them glare at me one last time before walking away."

            show kanade at center with shortmove

            ". . ."

            $ ex = "happytalk"

            k "[m]-"

            hide kanade
            show hold surprise
            with dissolve

            k "W-Whoa!"

            "I take her hand and start pulling her with me towards the exit."

            "She looks surprised for a moment, before she smiles."

            show hold smile

            k "Thanks for helping, [m]~"

            m ". . .Of course."

            m "Things would've gone bad if I was late."

            show hold surprise

            k "Maybe. But I trust you'd help me before anything bad happened."

            ". . ."

            "She's right. I would've."

            show hold smile

            ". . .But I betrayed her trust by not doing it immediately."

            "I hesitated."

            "Something deep inside of me. . . wanted to see how far things could've gone."

            "And I saw it."

            "I also had that delusion."

            "I'm disappointed in myself. . ."

            "I stop."

            $ ex = "pensive"

            hide hold 
            show kanade outfit ex at center
            with dissolve

            "[k] comes forward and looks at me, and immediately gets worried."

            $ ex = "talk"

            k "H-Hey, what's wrong?"

            $ ex = "pensive"

            m ". . .I'm sorry, [k]."

            $ ex = "talk"

            k "A-About what?"

            $ ex = "pensive"

            m ". . ."

            m ". . . . ."

            m "Honestly, I. . . I wanted to help you."

            m "My body just wouldn't listen to me. "

            m "I wanted to move immediately, but I couldn't do anything before they got physical with you."

            m "A-And. . . t-there's another reason. I don't know exactly what it is and I can't tell you, but. . ."

            m "I-I'm sorry. . ."

            "I've never felt more regret."

            "That wasn't right."

            "I let my girlfriend get harrassed because I. . . I what?"

            "Wanted to see it?"

            "I won't do that again."

            play audio "Heartbeat.mp3"

            "{i}Not without her permission.{/i}"

            ". . ."

            "Permission to do what exactly?"

            "Dammit."

            $ ex = "happytalk"

            k "H-Hey, it's okay!"

            k "Don't worry! I get it, we've been walking around all day. You must've been tired."

            $ ex = "neutral"

            m "That doesn't excuse me for not stepping up. . ."

            $ ex = "happytalk"

            k "Gosh, okay. Fine. Then. . . you have to make it up for me later, okay?"

            $ ex = "neutral"

            m "I'll do anything you want. Twice. Three times. Maybe even for a whole day. I'll be yours."

            $ ex = "happytalkce"

            k "Teehee~ You do that already, dummy. Aww, but I'll take it! "

            $ ex = "happytalk"

            k "You gotta pay me back, soon, okay?"

            $ ex = "grin"

            m "Yes. Let me."

            "I grip her tightly."

            $ ex = "happytalk"

            k "Okay, let's head home! And let's have a lot of fun when we get back, too!"

            $ ex = "grin"

            m ". . ."

            m "Right."

            m "Let's do that."

            "Our date ended on a happy note."

            "But I wanted to leave on {i}just{/i} that."

            "Not also. . . filled with this regret and gross desire."

            "Shit. . ."

            "I'm sorry, [k]. . ."

            "After a long ride home, the both of us ended up way too tired to do anything, so we just slept in each other's arms."
 
            $ renpy.end_replay()

            jump prologue4







