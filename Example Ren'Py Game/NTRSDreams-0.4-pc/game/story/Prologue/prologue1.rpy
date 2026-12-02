label prologue1:
    if SkipIntro:
        jump wakeup

    play music nicevibe1
    
    scene bg street morning

    show screen centeredbox("{i}7:30 AM{/i}")
    pause
    hide screen centeredbox

    m ". . ."

    m ". . . . ."
 
    m "Jeez, what's taking her so long?"
    
    """It's 7:30 on a Monday morning. Normal people would be rushing to school, but we live close enough that we can take our time.

    Well. . . 

    Usually, at least.

    Because my girlfriend hasn't come out of her house yet. . . 

    Look, I get it. Mondays are hard on everyone. But the start of the week hits her harder than most.

    So, she's probably still sleeping."""

    m "*{i}Sigh{/i}*"

    "I really should've seen this coming."

    "I might as well get her up. . . "

    scene bg girl home with dissolve

    "Yep, she's not in the living room."

    scene bg girl kitchen with dissolve

    "Not cooking breakfast either."

    "Pfft, not like she can anyway."

    "Next best guess is that she's showering."
    
    jump wakeup

label wakeup:
    if SkipIntro:
        jump PrologueClassroom1

    if _in_replay:
        show screen Replayexit

    scene bg girl hall with dissolve

    "Can't hear the water running. Doesn't sound like anyone's in there, either."

    "Which means. . . "

    m "Haaa. . . "

    "I roll my eyes, walk up to her bedroom, and knock on her door."

    ". . ."

    "Nothing."

    "Well, no. I actually {i}can{/i} hear her. I just don't want to acknowledge it."

    "Muffled voice" "{size=-5}Zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz. . . . . ."

    "She's snoring so loudly like she doesn't care."

    "Dammit."

    "I lift my hand and knock harder on the door."

    m "[k]!! Wake up!"

    "Still no response."

    "I wait for a good minute just to see if she can wake up before I walk in."

    scene bg girl room with fade
    stop music fadeout 2

    "As soon as I step through the door, I see my beloved oversleeper lazily sprawled on her bed."

    show p1 drool with fade

    k "{size=+10}Zzzzzzzzzzzzzz"

    ". . . . . ."

    show p1 catface  

    play music theme

    k "Mmmm. . . . So good~~~"

    ". . . . . . . . ."

    "The impatience I had until now basically disappears when I see her."

    show p1 smile  
    
    "I must've seen her like this hundreds of times already, but. . .  I'm still not used to it."

    "I still get flustered seeing her exposed even a little bit."

    "[k], my cute and sexy girlfriend."

    "Her long and slender legs stretch out and softly press against each other."

    "Her modest, perfect chest rises up and down as she breathes."

    "Her adorable face, marred by the trails of drool dripping down her chin, scrunches up in her sleep."

    "And the way she scratches at her tight stomach, almost like an old man with a big belly."

    ". . . "

    "Haaa. . . ."

    "This girl's a complete mess."

    "My very own idiot girlfriend continues to snore, most likely knowing she's going to be late."

    "She takes pride in the weirdest things."

    "Damn, I should've woken up earlier. I could've helped her if we had more time."

    "I really should be used to this already."

    "But maybe it's because we started dating recently that I've become more aware of. . .  all of this."

    "[k] and I are childhood friends. We basically grew up together as neighbors. And since our parents were away for work all of the time, we were always together."

    "And soon enough, we started feeling things for each other."

    "Things got a bit awkward when I first realized I loved her, though. I started acting like. . . a dick."

    "We've had a couple fights because of that. Even a big one recently that really tested our relationship."

    "But after I stepped in to save her from a bunch of guys harrassing her, she took the initiative and asked me out."

    "Well, it was more like she {i}demanded{/i} we start dating."

    "That's just how she is. She doesn't care. She'll do whatever she wants, whenever she wants."

    "Honestly, I still can't believe that we're an actual couple now. I feel like I don't deserve her at all."

    show p1 smile  

    "But if she picked me. . .  Why should I question it?"

    k "Mmmmn~ Hmm. . . . Nn. . . . Hm. . . ?"

    show p1 halftalk  

    k "Hm? [m]? That you?"

    k ". . . ? Hey. . .  Why're you're covered in a buncha candy?"

    show p1 halfawake

    m ". . ."

    "I roll my eyes and tap her knee."

    m "Good morning, [k]."

    show p1 catawake  

    "She blinks a couple times before opening up her gorgeous eyes."

    show p1 talk   

    k "Mhm~ Mornin', [m]!"

    show p1 catawake  

    m "Do you know what time it is?"

    show p1 talk   

    k "Hmm. . . . . Past 8?"

    show p1 catawake  

    m "Not yet, but you're close."

    m "Wha- Hey, what the hell? You expecting to wake up late or something?" with vpunch

    show p1 talk  

    k "Loook, mornings suck! If I'm gonna be late I might as well enjoy it."

    k "Besides! Sleeping's good for my beauty!"

    show p1 catawake

    m "Right."

    m "The drool all around your mouth and clothes are definitely 'beautiful'."

    show p1 talk

    k "Ohh, shut up. I can't help it."

    $ renpy.pause(1) #kanadebrainbootingup
    
    show p1 grin   

    k "Orrr~ "

    k "My dear boyfriend~♡︎ \nDoes my saliva turn you on?"

    """My heart jumps.

    Listen. As a guy without much experience, it kind of does.

    But I can't let her know that. She'd tease me about it for weeks.

    I wouldn't mind, but it's still embarrassing.

    So I put up a front and scoff at her."""

    m "How 'bout you shut up, now."

    m "C'mon, already, [k]. Get up. You'll take like an hour or whatever to get ready, so I might as well cook you something downstairs."
    
    stop music fadeout (5)
    show p1 happymo   

    k "Really?! Thanks~!!"

    "This is just another day in our life, where my carefree girlfriend acts how she likes."

    scene bg street morning with fade
###End of Wakeup Label
    $ renpy.end_replay()

#Scene change to walking towards schoolabout:blank#blocked
    $ ex = "happytalkce"
    show kanade outfit ex at center, pop

    play music vibe2

    k "Whooo!!! It's so nice out!!"

    $ ex = "grin"

    m "It is."

    m "It would've been nicer about an hour ago. But you just had to take your time. . . "

    $ ex = "happytalk"
    
    k "Oh hush! We're already late, so stop whining. Just be glad I'm still going."

    $ ex = "smugtalk"

    k "Or what? Should we just ditch today? I wouldn't mind!"

    $ ex = "smug"

    m "N-No! Ah, dammit. Fine. Let's just get going then. . . "

    $ ex = "happytalkce"

    k "Okaaaay~♪"
    

    scene bg city street     
    $ ex = "grin"
    show kanade outfit ex at right

    with dissolve

    """The two of us make our way down our street, then turn the corner and head down towards our small city.

    It's a decently sized town where most people knew each other. But we still tend to get visitors just passing by.

    Our school {i}is{/i} a bit popular because of our high test scores.

    And. . .  other reasons."""
 
    show wakana at left with dissolve 

    "Before we knew it, we ended up in front of the local grocery store."

    show wakana talk

    "Worker" "Wow, you two are pretty late today."

    show wakana 

    m "[k]'s fault. As usual."

    $ ex = "angrytalk"

    k "Hey! I told you to hush!"

    $ ex = "angry"

    m "Am I wrong?"

    $ ex = "happytalk"

    k "No. But still!"

    $ ex = "neutral"

    show wakana talk

    "Worker" "Ahaha. Hey, [k]. Wake up earlier, and I'll hook you up with some of the good stuff before we open up."

    show wakana 

    $ ex = "happytalkce"

    k "Seriously?! I'll try next time, then!"

    hide wakana with moveoutleft

    $ ex = "happytalk"

    show kanade outfit ex at center with shortmove

    k "You hear that? Freebies!"

    $ ex = "neutral"

    m "Lucky you, huh? Definitely no favoritism there."

    $ ex = "smugtalk"

    k "I always knew being pretty had its perks~"

    $ ex = "smug"

    play audio "Heartbeat.mp3"

    $ renpy.pause(0.5)
    window show

    $ ex = "pensive" 

    ". . . . ."

    $ ex = "talk"

    k happytalk "Hey? What's up?"

    $ ex = "pensive"

    m "Nothing."

    stop music fadeout (6)

    $ ex = "neutral"

    "After turning on a couple more corners, we finally ended up at school."

###School Scene (Panty shot)
label schoolpanty:

    scene bg school ext day 
    show kanade outfit ex at right 
    with fade
    play music vibe3

    "Tsk. . .  Everyone's still in class. It's gonna be awkward trying to sneak in."

    "In contrast to my worries. . . "
    
    $ ex = "happytalk"

    k "Wow~ You can see {i}everyone{/i} in there!"
    
    $ ex = "neutral"

    m "Yeah. So let's try being careful going in, okay?"

    $ ex = "happytalkce"

    k "Sure thing!"

    $ ex = "grin"

    scene bg school hallway day 
    show kanade outfit ex at right
    with dissolve

    "In the end, it took us about twenty minutes to get here."

    "The first couple periods should be ending soon, so we might as well wait for the break."

    "Before I could say anything to [k] however. . . "

    $ ex = "sadbigsigh"

    show kanade outfit ex at center with shortmove

    k "Uuugh, now that we're here I'm starting to regret it."

    $ ex = "poutce" 

    "She lets out a giant sigh."

    $ ex = "sadbigsigh"

    k "Why do we even need to be here? We're graduating in a few months anyways."

    $ ex = "poutce"

    m "They probably wanna keep our attendance up to look good or something. That's just how our school works, I guess."

    $ ex = "talk"

    k "Laaaame."

    $ ex = "happytalk"

    k "Well, whatev."

    hide kanade outfit ex
    
    show p2 grin

    with dissolve

    "With a glint in her eye, she leans forward and grins at me."

    show p2 talk

    k "At least I get to keep wearing this cute uniform♡"

    k "Right?"

    show p2 grin

    m "Yeah, it looks great on you."

    show kanade outfit ex at center
    hide p2

    with dissolve
    
    $ ex = "happytalkce"

    k "Hehe~ Thanks! Love you♡"

    $ ex = "grin"

    m "Love you, too."

    "She really does look cute in her uniform, though."

    "Almost too cute."

    "After waiting for a few more minutes, we make our way to our classroom."

    "I turn to [k] and put on my most serious face I could make."

    m "Listen [k]. We have to be sneaky when we go in, alright? Don't make it obvious that we're coming in late."

    $ ex = "talk"

    k "I mean I guess? What's the point though? I bet everyone already knows."

    $ ex = "neutral"

    m "I'm just paranoid or whatever. Look. Can you try for my sake of mind? Please?"

    "[k] looks me in the eyes, almost studying me. I'm slowly getting hope that she'll actually listen to me."

    $ ex = "happytalk"

    k "Sure. Right. Definitely."

    $ ex = "neutral"

    m ". . . . ."

    m "[k]. Don't."

    $ ex = "smugtalk"

    k "Don't what? I said okay."

    $ ex = "smug"

    "Dammit. She's decided she wants to fuck with me."

    "But the more I try to stop her, the more she'll make it worse. . . "

    "I just. . .  have to accept my fate."

    $ ex = "grin"

    "[k] grins and pokes at me, inching us closer to the classroom door."

    $ ex = "happytalkce"

    k "C'mon, c'mon~ Let's go~!"

    $ ex = "grince"

    m "Fine. . ."

    "I grab the door, and slowly open it up."

    jump PrologueClassroom1
    

####Inside Classroom
label PrologueClassroom1:
    
    if _in_replay:
        show screen Replayexit
    if SkipIntro:
        jump prologuehomesex
        
    play sound "dooropen.mp3"
    scene bg classroom day with fade
    

    $ ex = "happytalkce"

    show kanade outfit ex at center  
    
    k "GOOOOOOOOOOOD MORNINGGG~!!!" with vpunch

    $ ex = "grin"
    
    "God dammit!!!!"

    "All eyes turn to us, thanks to [k]'s obnoxiously loud voice."
    
    "Classmate A" "Yo! Mornin' [k]!"

    "Classmate B" "What's the time on that? An hour?"

    "Classmate C" "Hour and a half, maybe?"

    "Classmate D" "Fuck, she really is cute. . . "

    "Classmate E" "Fuckin' [m], lucky bastard!"

    "As usual, the class is making a ruckus because of [k]."

    "Which also includes the scathing glares from a couple of our classmates."

    $ ex = "happytalk"

    k "Aww, c'mon~! We didn't take that long. Maaaybe like, an hour and a minute max, yeah?"

    $ ex = "neutral"

    show a happytalk at left with dissolve
    show kanade outfit ex at right with shortmove

    "Anzu" "Seriously, [k] you gotta wake up earlier!"

    show a smile

    $ ex = "happytalk"    

    k "But, like, it's hard~! Besides, you end up late a buncha times too, Anzu."

    $ ex = "neutral"
    show a happytalk
    "Anzu" "Yeah, but not as much as you!!"
    
    $ ex = "happytalkce"

    k "Hehe~ True."

    $ ex = "grin"

    hide kanade outfit ex
    hide a 
    with dissolve

    "The both of us head towards our desks; [k]'s in the front, mine a few seats behind her."

    """
    Because our school doesn't have any good spots to eat outside, everyone hangs out inside the classroom during our breaks.

    Which is basically the reason why I wanted to be quiet in the first place. . .  
    
    Now all of the attention's on us.

    . . . I'm an idiot. {p}They would have made a fuss whether we came in quietly or not.

    Why? Because [k] is an idol here. 

    [k]'s always been a popular girl, but people really started paying attention to her after we got into high school.

    I mean, obviously. She's gorgeous, fun to be around, she's kind to everyone, and she's confident.

    Which means she's always at the center of attention.

    Sometimes. . .  for the wrong reasons."""

    stop music fadeout(5)

    k "Huuh?! No way!!" with vpunch

    "Classmate B" "Holy shit. . . "

    show p1 flash with dissolve

    play audio "Heartbeat.mp3"

    "After slamming her hands against the desk and leaning closer to Anzu, [k] bends over too far and flashes the entire classroom."

    "Classmate D" "Pure white today. . . "

    "Classmate C" "Man, that shit is {i}so{/i} tight on her, what the fuck is she thinking?"

    "Classmate A" "D-Dude, can you see it?! You can see it, right?!"

    "Classmate E" "So fucking hot. . . "

    "Masaya" "Yo, [m]! Mornin'!"

    m ". . . . . ."

    "Masaya" "Hm? Ahh, right. She's uh, she's doing it again. {p}The heck is she even thinking? Is she doing it on purpose?"

    ". . ."

    ". . . . ."

    "Masaya" "[m]?"

    m "O-Oh shit, sorry Masaya. I didn't notice you."

    "Masaya" "'Course you didn't. Not when your girlfriend's doing {i}that{/i}."

    """Right.

    Now that I've snapped out of it, I notice that everyone else is staring at her ass.

    . . ."""

    play audio "Heartbeat.mp3"

    """My throat's dry.

    My girlfriend is attractive. {p}Unfairly so.

    Her amazing looks combined with her teasing and playful personality have every guy that sees her lusting after her.

    For strangers around town, that's fine. But the guys in class?

    They know we're dating.

    But that doesn't stop them from getting excited over her doing stuff like this.
    
    . . .
    
    . . . . .Why am I getting hard at that?

    I used to get annoyed that she was so friendly and casual with other guys, but I got over that not too long ago. {p}At least I think so.

    But now I'm. . . feeling something else?

    . . . . .

    Nah.

    I'm just getting excited as well, seeing her panties in public.

    But still, she was going too far."""

    hide p1 flash 
    show kanade outfit ex at center 
    with dissolve

    play music vibe3

    "So I walk up to her and push her a bit to make her fix her posture."

    $ ex = "talk"

    show kanade outfit ex at center, pop

    k "Oops!"

    $ ex = "pensive"

    "The guys in the back groan at me."

    "[k] glances at me confused for a bit, but when she notices how messy her skirt is, she smiles."

    $ ex = "happytalk"

    k "Thanks, [m]~"

    $ ex = "neutral"

    m "Y-Yeah. . . No problem."

    "But really, why am I so bothered by this. . .?"

    "I get back to my seat and plop my head on my desk, already exhausted."

    hide kanade outfit ex
    show mas htalk at right
    with dissolve

    "Masaya" "It's tough being her boyfriend, isn't it?"

    show mas neutral

    m "Yeah. I keep telling her to be more mindful, but she just doesn't listen."

    ". . ."

    "I turn to my right and finally look at my friend in the eyes."

    show mas neutral at center with move

    m "Sorry, Masaya. Morning."

    show mas htalk

    "Masaya" "Yeah. Glad you made it."

    show mas neutral

    """Masaya's a friend I made in our first year.

    He's a fairly popular guy, and he tried to hit on [k] when they first met.

    But after finding out we liked each other, he gave up and decided to just be our friend.

    I like him.

    Popular guys tend to be assholes. But Masaya's been a cool guy.

    And I know he's not secretly aiming for [k] since he's madly in love with his current girlfriend."""

    m "What've you guys done today?"

    show mas talk

    "Masaya" "Nothin' much. The teach was as boring as ever."

    "Masaya" "And everyone was completely checked out 'cus [k] wasn't here."

    show mas neutral

    ". . ."

    m "Yeah. Makes sense."

    m "So what's going on later?"

    show mas talk

    stop music fadeout(4)

    "Masaya" "Right, so. . ."

    hide mas with dissolve

    "School came and went like normal, and eventually we finally got out."

    $ renpy.end_replay()

#### Walk home

label pwalkhome:
    if _in_replay:
        show screen Replayexit
    if SkipIntro:
        jump daycycle
    
    $ ex = "sadbigsigh"
    scene bg city street  
    show kanade outfit ex at center
    with fade
    play music vibe2

    k "Haaaa. . . School sucks as always."

    $ ex = "happytalk"

    k "But at least Anzu's there! Makes it less boring!"

    $ ex = "neutral"

    m "I guess, so. Would be better if you actually focused, though."

    $ ex = "happytalkce"

    k "Lalala~ Can't hear you."

    $ ex = "grin"

    m "Mhm. Sure. I won't help you if you fail your test next time."

    $ ex = "sadbigsigh"

    k "Sorry!! I'll do better next time."

    $ ex = "poutce"

    "She lifts her hands up to me to pray like I'm a god."

    $ ex = "grince"

    "I simply put a hand on her head and shake her around a bit."

    m "You better. Stupid."

    $ ex = "happytalkce"

    k "I'll try, at least! Hehe~"

    $ ex = "grin"

    "I love it when she acts like this. . . "

    "We were about halfway back home when we passed by a couple of guys."

    show kanade outfit ex at right with shortmove

    "They simply nodded at us as we walked by, but. . .  Something felt off."

    $ ex = "neutral"

    "So I glanced back, and saw that they were grinning at [k]."

    "Man" "Damn dude. You see that?"

    play audio "Heartbeat.mp3"

    "Nonchalant Man" "{i}*Whistle*{/i} She's hot as fuck. But she's got a dude with her."

    $ ex = "sideeye"

    "Man" "'Course she does. Yo, if she's ever alone, let's make our move."

    play audio "Heartbeat.mp3"

    "Nonchalant Man" "With a bod like that, she's probably a {i}real{/i} good fuck♪"
    
    "Man" "Hehehe♪"

    ". . ."

    "The two of them walk away, giggling and scheming to try to get with my girlfriend."

    $ ex = "neutral"

    "It's a daily occurrence. Hearing comments like that's become completely normal at this point."

    ". . ."

    "But this feeling. . . What is it?"

    "Damn, the hell's wrong with me?"

    "At some point I stopped walking, leaving [k] to walk a bit ahead of me."

    $ ex = "talk"

    show kanade outfit ex at center with shortmove

    k "Heeey~" 

    $ ex = "neutral"

    "I finally got back to my senses when she started waving right in front of my eyes."

    $ ex = "happytalk"

    k "You good? Light still on in there?"

    $ ex = "neutral"

    m "W-Wha?"

    $ ex = "talk"

    k "You weren't moving for a bit. What's up, [m]?"

    $ ex = "neutral"

    "I didn't expect her to notice. . . But still, I'm curious. . ."

    m "I, uh. . ."

    m "Did you hear what those guys said just now?"

    $ ex = "talk"

    k "Hm? Yeah? What about it?"

    $ ex = "neutral"

    "She looks completely unbothered. {p}Like she doesn't care at all."

    m "Are you never bothered by stuff like that?"

    $ ex = "sideeye"

    "She pauses for a second and stares into thin air."

    k "Hmmmmmmmmmmm. . ."

    $ ex = "pensive"

    "She shrugs."

    $ ex = "talk"

    k "Nope."

    k "It's a given they'd say stuff like that, right?"

    $ ex = "confidenttalk"

    k "I mean, look at me! I'm hot!!"

    $ ex = "happytalk"

    k "So I take it as some offhand compliments."

    k "To be honest, it'd be weird if they never said anything."

    $ ex = "grin"

    m "Are you serious?"

    $ ex = "happytalkce"

    k "Hehehe~ I'm mostly joking."

    $ ex = "talk"

    k "I mean, {i}sometimes{/i} the way they talk about me or look at me makes me uncomfortable. {p}But really it doesn't matter to me."

    k "It's not like that it's my fault they think like that. I'm just doing my own thing."

    $ ex = "neutral"

    m "Right. . . Yeah. Yeah, that's you, alright."

    $ ex = "pensive"

    k ". . . . ."

    $ ex = "talk"

    k "Hey, if it bothers you, I guess I can tone down the way I act a bit?"

    $ ex = "pensive"

    m "What? You're offering after all the times I already told you to?"

    "She pouts and taps my shoulder. {p}I just laugh."

    m "If you haven't yet, then don't start. You're perfect the way you are. I don't want you changing to make me happy."

    m "It's on those assholes to stop thinking with their dicks."

    $ ex = "talk"

    k "Hmmm. . . {p}Okay."

    $ ex = "happytalk"

    stop music fadeout(5)

    k "Thanks, though, [m]. Love you♡"

    $ ex = "grince"

    "After a nice walk, we finally ended up at home."

#### Home sex 1
    jump prologuehomesex











 









    























    










