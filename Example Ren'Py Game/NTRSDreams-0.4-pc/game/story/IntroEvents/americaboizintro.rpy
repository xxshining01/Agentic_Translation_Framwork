label AmericaBoiIntro:

    $ AmerIntroDone = True

    $ ex = "neutral"

    play music vibe2

    show kanade outfit ex at right
    
    "When we got to school, the air around us seemed a little different."

    "It wasn't the kind of tension that [k] and I were dealing with last time."

    "It was a sort of. . . excitement? Like everyone was waiting with bated breath for something."

    $ ex = "happytalk"

    k "Hmm. . . What's going on?"

    $ ex = "neutral"

    m "No clue. . ."

    "As the two of us enter our class, Anzu catches us and runs towards us with a smile."

    show a happytalk at left with moveinleft 

    "Anzu" "Guys, guys! Did you hear?!" with vpunch

    show a smile

    $ ex = "sur-talk"

    k "H-Hmm? What's up?"

    $ ex = "sur"

    show mas neutral at lef behind a with moveinleft 

    "Masaya walks over and smiles."

    show mas htalk

    "Masaya" "We're getting some transfer students!"

    show mas neutral
    $ ex = "happytalk"

    k "Whoa, really?!"

    $ ex = "neutral"

    "Huh. That's pretty surprising. We're getting transfer students despite there being like 4 months left of school?"

    "That's kind of nuts, isn't it?"

    show mas htalk 

    "Masaya" "Get this, they're transfers coming over from America."
    
    show mas neutral

    m "Now {i}that's{/i} crazy. What for?"

    show a happytalk at pop

    "Anzu" "The principal said they're here to help with our basketball team apprently."

    show a smile
    show mas htalk

    "Masaya" "Tsk. It's 'cus our guys are trash."

    show mas neutral

    "Ah, right. Masaya's a huge fan of basketball. I don't know too much about it, but it's always fun hearing him rant about how shit our team is."

    show mas htalk

    "Masaya" "But this is exciting! There's two of them. Supposedly the 'worst' of their team back home, but c'mon! You know that the worst over there is the best here!"

    show mas neutral

    m "That. . . doesn't sound right."

    $ ex = "smugtalk"

    k "That's a little mean to us, Masaya~"

    $ ex = "smug"
    show mas htalk

    "Masaya" "Ya think? I dunno. I'm just hype to meet them!"

    $ ex = "neutral"
    show mas neutral

    m "Honestly, I kinda get it. It {i}is{/i} a little exciting. Who doesn't like seeing some real athletes work out?"

    m "And if they're cool, we could get some new friends, right?"

    "Masaya trembles, then grabs me and pulls me into a headlock."

    show a smile at left behind mas

    show mas htalk:
        subpixel True 
        xpos 0.3 yzoom 1.0 zoom 1.0 
        linear 0.20 xpos 0.3 yzoom 1.0 zoom 2.25 
    with Pause(0.30)
    show mas htalk:
        xpos 0.3 yzoom 1.0 zoom 2.25 

    "Masaya" "[m]! ! ! My brother! You get me!" with vpunch

    "He hugs me tightly and swings me around the room."

    "This fucking guy! ! This shit hurts!"

    $ ex = "happytalkce"

    k "Alright boys, shush shush. The bell's gonna ring soon."

    $ ex = "neutral"

    show mas htalk

    "Masaya" "You're just jealous I'm touching your man!"

    show mas

    $ ex = "happytalk"

    k "I am! So let him go and give him back~!"

    $ ex = "grin"

    show mas neutral at center:
        subpixel True
        zoom 1.0    

    "Masaya laughs and releases me from hell."

    "I cough a little bit and hit his arm."

    m "Watch your strength, man. Felt like I was gonna die."

    show mas htalk at lef behind a with shortmove

    "Masaya" "Haha, my bad, my bad."

    show mas neutral
    $ ex = "kiss"
    $ renpy.pause(0.7)
    $ ex = "angry"

    hide mas with moveoutleft

    "Kanade gives me a kiss on the cheek, then glares at Masaya. He simply laughs and walks over to his seat."

    m "Thanks, [k]."

    $ ex = "happytalk"

    k "You're mine~ I won't even let boys take you."

    $ ex = "grin"

    hide kanade
    hide a
    with moveoutleft

    m "Right, right, I'll catch you later."

    play audio "bell.mp3"

    "The bell rings."

    "The people in our class start chattering, wondering what kind of guys that are joining us."

    "They actually get so loud that it's starting to hurt."

    "Mr. Sanada walks in and claps his hand."

    "Mr. Sanada" "Alright, alright, silence!"

    "His voice shuts everyone up."

    "Mr. Sanada" "Let's get this out of the way. We have two new students from America."

    play audio "Heartbeat.mp3"

    "My heart starts pounding. It's been a while since we've had new people in our class."

    "Mr. Sanada" "They'll only be with us for a short while, but treat them right regardless."

    "Mr. Sanada" "Boys, come in."

    play audio "dooropen.mp3"

    "The sliding door opens with a creak, attracting everyone's view towards it."

    "? ? ?" "Yes, sir."

    "A deep voice. One that you don't hear too much of around here."

    show eman neutral at left with moveinright

    "The first guy walks in. He's tall. Super tall. He's got dark skin, and muscles that I could only ever dream of having. His clothes are tight, and seemingly ironed. Not to mention his freshly shaved head."

    "He sorta seems like a serious type given the way he's walking. Back super straight, a neutral expression. . . I dunno. I've heard of some Americans that act like military guys even though they aren't."

    show mark neutral at right with moveinright

    "Then the second one walks in, and he seems like the opposite of the first."
    
    "He has a bit of a slouch, and messy clothes. His dreads are tied back, but still hanging on the sides a bit. And the look on his face just screams that he'd rather be anywhere else."

    "Everyone in the room watches them as they head towards Mr. Sanada."

    "The first guy flashes a bright smile and winks at us."

    show eman talk

    em "What's up, guys? My name's Emmanuel. I'm transferring over from a school in California. It's my first time in Japan, so I'm excited to be here."

    show eman neutral

    "The class starts whispering before one quickly raises his hand."

    "Classmate A" "Emmanuel! How tall are you?!"

    show eman talk

    em "Hm? I'm 6'4."

    show eman neutral

    "Classmate B" "What's that in metric. . .?"

    "Classmate C" "Almost two meters. . . !"

    "Classmate B" "Holy shit!"

    show eman talk

    em "I ain't even the tallest guy around!"

    show eman neutral

    "I see a couple of the guys grin and pump their fists."

    "Others stare at him wide-eyed, admiring his confidence."

    "Honestly, he can give Yuuji a run for his money. He seems pretty chill."

    show mark talk

    ma "Yo. I'm Mark. I was in the same school as E-man. I'm used to this shit already, so don't worry about me."

    show mark neutral

    "His energy is different from Emmanuel's, but he still seemed alright."

    "I can see a couple guys get even more excited at his attitude. Maybe it's something like that trope where the lazy guy gets serious and it's hype? I dunno."

    "The way he looks is pretty cool, though."

    hide mark
    hide eman
    with dissolve

    "I wonder what [k] thinks-"

    stop music fadeout 3

    show ameboys intro 1-1 with dissolve

    play audio "HeartbeatMultiple.mp3"

    #HEARTBEAT SOUND

    ". . ."

    ". . . . ."

    ". . . . . . . ."

    "She's. . . not even doing anything. She looks normal. She's smiling and greeting them just like everyone else."

    "So why am I getting. . . hard?"

    hide ameboys with dissolve

    "I look up at Emmanuel. He's still smiling at everyone. He looks at [k] a couple of times, but it doesn't seem she interests him."

    show mark grin at right with dissolve

    "But Mark. . ."

    "He's. . ." 

    play audio "Heartbeat.mp3"
    
    "He's looking at her. Just like the other guys do. . ."

    "He wants to fuck her."

    "A new student at our school already wants her."

    "And not to mention. . . I've heard black guys tend to have. . ."

    "I unconsciously gulp."

    hide mark with dissolve

    "No, no, shut up, shut up. If I keep thinking about this, I'm gonna go insane."

    show ameboys intro 1-2 with dissolve

    "Despite my efforts, [k] looks back at me."

    "She looks surprised for a moment, but then, grins at me."

    "Imaginary [k]" "{i}We'll talk later{/i}"

    "It's safe to say that I couldn't pay attention at all after that."

    scene bg classroom day
    $ ex = "neutral"
    with fade
    play music nicevibe1

    "Lunch Time."

    "The other guys are crowding around the two new students."

    "Emmanuel and Mark look completely nonchalant, as if they've been through this a million times already."

    "The two of them carry an energy that I'm not really used to. The only thing comparable would be Yuuji, who stands as {i}the{/i} guy for our school."

    "They're. . . cool."

    "And Mark, at least, is already eyeing up my girl."

    "I gulp again."

    "The two of them are way more fit with me. They're basketball stars. Super healthy and strong."

    "They've just transferred and they're already gathering a lot of attention."

    play audio "HeartbeatMultiple.mp3"

    "What if [k]. . ."

    "What if she's interested. . .?"

    "How would they treat her. . ."

    "Would they treat her gently. . .? Or rough despite their size. . .?"

    "Would they even take turns or. . . since they're friends would they take her at the same time. . .?"

    "I don't know if I'm-"

    k "Phoo~"

    m "The hell?!" with vpunch

    $ ex = "smug"

    show kanade outfit ex at right with dissolve

    "I turn and see [k] standing right next to me with a wide grin."

    m "[k]. . . You scared the shit outta me."

    $ ex = "smugtalk"

    k "I did~ Why? I've been poking you for the past few minutes and you still didn't notice me."

    k "Aww, how sad! My boyfriend's completely ignoring me~"

    $ ex = "smug"

    show kanade outfit ex at center with shortmove    
    show kanade outfit ex:
        subpixel True 
        ease 0.5 ypos 2.32 zoom 2.46 

    "She leans on my shoulder and gets close to my face."

    play audio "Heartbeat.mp3"

    "I can feel her breath against my ear."

    $ ex = "smugtalk"

    k "I can't believe my boyfriend's already fantasizing about me sleeping with the new guys~"

    $ ex = "smug"

    play audio "Heartbeat.mp3"

    #Heartbeat!!

    m "N-No, I'm not. . ."

    "[k] just smiles at me and pokes my cheek."

    $ ex = "smugtalk"

    k "Don't lie~"

    $ ex = "smug"

    m ". . ."

    m "Fine. I was."

    $ ex = "happytalk"

    k "Good~"

    show kanade outfit ex:
        subpixel True 
        ease 0.5 ypos 1.00 zoom 1.00

    $ ex = "neutral"

    "She simply smiles and looks at them."

    m "W-What do you think?"

    $ ex = "happytalk"

    k "Hm? Oh they seem pretty chill. Sports guys are cool. We don't have too many of them at our school, do we? I remember we kept getting kicked out of tournaments 'cause of how bad we were."

    k "Not to mention they're from overseas! I wonder how different things are over there."

    $ ex = "happytalkce"

    k "And they're super tall! Never seen anyone at that height around here before."

    $ ex = "neutral"

    m "I-I mean. . . About the. . ."

    $ ex = "sur-talk"

    k "Hm? Oh, yeah."

    $ ex = "talk"
    
    k "Hmm. . . {w}Honestly I don't know yet. I don't want to spring that on them since they just got here, y'know?"

    $ ex = "smug"

    "Suddenly, [k]'s face lights up and she puts on her usual, teasing grin."

    $ ex = "smugtalk"

    k "Maybe I'll get to know them first before we have our fun~"

    k "What do you think about that, [m]? Maybe I'll be their international girlfriend for a while~"

    $ ex = "smug"

    "My cock stiffens."

    m ". . . [k]."

    $ ex = "smugtalk"

    k "Yes~?"

    $ ex = "smug"

    m "I love you."

    $ ex = "smugtalk"

    k "Thanks~ I love you too."

    $ ex = "kiss"

    "She kisses my cheek."

    $ ex = "happytalk"

    k "I just wanna be friends with them first before we do anything. That sound good?"
    $ ex = "neutral"

    m "Sure. As long as you're comfortable."

    $ ex = "smugtalk"

    k "Mhm~ But when I'm ready? We're gonna have fun~"

    $ ex = "smug"

    "I gulp again."

    "She's willing. She's okay with sleeping with them. . ."

    $ ex = "neutral"

    "Fuck."

    "Now I've just gotta calm down and get through the rest of this day without nutting. . ."

    jump schoolcycle

    



    



