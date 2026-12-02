label First_Maid_Job:
    if _in_replay:
        show screen Replayexit

    $ FirstMaidJob = True
    $ Home_After_First_Maid = True

    ## Continuing off from Afternoon Events Tree line 21, or daycycle_maid-Together line 301.

    # Scene fade
    scene bg maidcafe with fade

    play music sex3

    "I'm sitting in the corner of the cafe."

    "Now that I think about it, the cafe's set up a little weirdly."

    "It's like. . . there are kind of some dividers in the restaurant."

    "The seating arrangement is set up so the workers can move easily, but it's pretty tough being able to see past other customers."

    "A couple of the maids pass by."

    "Man. . . I love [k], but even I can appreciate how cute these girls are. And. . . erotic, sure."

    "After a bit, there's a sound of amazement from customers at the other end of the cafe."

    "Hmm?"

    "What's going on?"

    "What could have happened to make people make that kind of-"

    ". . ."

    # Insert maid outfit Kanade.
    $ noutfit = "maid"
    $ nex = "happytalkce"
    show nkanade noutfit nex at center, pop with dissolve

    "[k] walks out, dressed perfectly like a maid."

    "Fuck."

    "She looks so cute, but. . . the way she's wearing that outfit. . ."

    "It's hugging her waist tightly, and the colors emphasize her chest. . ."

    $ nex = "grin"

    "From here I can see exactly how the guys are looking at her."

    "And most of them can barely hide the grins on their faces."

    show nkanade noutfit nex at right with move
    show maid neutral at left with moveinleft

    "Following behind her with a casual smirk is the maid we met when we first dropped by."

    "It looks like the two of them talk for a moment before she comes by over here."

    $ nex = "pensive"

    "[k] has a blush on her face."

    "She hesitates for a moment, then finally relaxes on her feet, shifting on one leg. Extremely cutely I might add."

    $ nex = "happytalkce"

    k "Whadda ya think?"

    $ nex = "grin"

    show maid talk

    "Maid" "[k]. . . That's not what I told you to say."

    show maid neutral
    $ nex = "happytalk"

    k "Oh, c'mon, this is my boyfy. I wanted to talk to him first in this new fit~"

    $ nex = "neutral"
    show maid htalk

    "Maid" "Oh? Boyfriend?"

    show maid neutral

    "Her smile softens a bit."

    show maid htalk

    "Maid" "Gotcha."

    "Maid" "So? Answer her."

    show maid grin

    menu:

        "You look cute, [k].":
            m "You look really cute, [k]."

    m "Like. . . Really cute."

    $ nex = "grin"

    "[k] grins and shifts more."

    $ nex = "happytalkce"

    k "I do, don't I~"

    $ nex = "happytalk"

    k "Thanks, [m]~"

    $ nex = "grin"

    show maid htalk

    "Maid" "Since I guess you're gonna be a regular, lemme introduce myself, too."

    "Yuuko" "I'm Yuuko. Basically gonna be helping [k] get used to the job."

    "Yuuko" "Just lemme double check with you, Mr. Boyfriend."

    "Yuuko" "You sure you're comfortable with this?"

    "Yuuko" "[k] here's super cute. Bet you felt the atmosphere here change when she walked out."

    "Yuuko" "She'll probably be a favorite in no time."

    show maid neutral

    $ nex = "smug"

    "Little does she know, that's exactly what I want."

    "[k] is hiding a smirk behind Yuuko as well."

    m "That's fine. [k] wanted the job. I can't control what she wants."

    $ nex = "grin"

    m "And if she likes it, then I'll like it too."

    show maid htalk

    "Yuuko" "Heh. Gotcha."

    "Yuuko" "Okay, then, [k]. Let's start with [m] then."

    show maid neutral
    $ nex = "happytalk"

    k "Okaay~"

    k "Alright."

    hide maid neutral with moveoutleft
    show nkanade noutfit nex at center with move

    $ nex = "neutral"

    "Her expression changes, ever so slightly."

    "She's mostly the same, but there's a twinge of seriousness in her voice."

    $ nex = "happytalk"

    k "What can I get you, master?"

    $ nex = "neutral"

    m "Oh. . . Right, I have to order."

    $ nex = "happytalk"

    k "Duh, this is a cafe."

    $ nex = "neutral"

    m "Yeah, yeah, sorry. I'll uhh. . . how about a medium frap?"

    $ nex = "happytalk"

    k "Boring. But sure~"

    $ nex = "grin"

    "Yuuko" "[k]-"

    $ nex = "happytalk"

    k "I know, I'll only do that with him."


    $ nex = "grin"

    "She giggles."

    $ nex = "happytalk"

    k "Next one, I'll prove it. Don't worry."

    $ nex = "neutral"

    "She looks at me again."

    $ nex = "happytalk"

    k "Alright, I'll get that out to you soon, master~"

    $ nex = "grin"

    hide nkanade noutfit nex with moveoutleft

    "She throws an okay sign up at me before walking away with Yuuko."

    "The girls move over to the counter separating the floor from the kitchen."

    "After that, [k] winks at me one last time before focusing on her actual work."

    "Man. . . She really is cute."

    "Especially watching her like this, getting focused, taking something seriously."

    "Crazy to think this girl is mine."

    "She takes orders from some other cutomers with Yuuko's help, then finally grabs my drink and brings it to me."

    show nkanade noutfit nex at center with moveinright

    "She gives me a light bow."

    show nkanade noutfit nex at pop

    $ nex = "happytalkce"

    k "Enjoy your drink, Master~"

    $ nex = "grin"
    
    play audio "Heartbeat.mp3"

    m "Nnhk!"

    "Right in the heart."

    "R-Right. That's what they're supposed to do."

    "She just never did that with me because I'm her boyfriend."

    show nkanade noutfit nex at right with move
    show maid htalk at left with moveinleft

    "Yuuko" "Alright, good. Next one, [k]."

    show maid neutral

    $ nex = "happytalk"

    k "Okay~"

    hide nkanade 
    hide maid
    with moveoutleft

    "The two girls walk away from me."

    "[k] turns around and glances at me. . ."

    show maidjob1 1-1 with dissolve

    "Then flashes me her panties."

    "My eyes go wide."

    "She made it look completely natural--like she didn't mean to do that at all."

    "And the best part?"

    "There are other guys that saw."

    hide maidjob1 with dissolve

    "And yet [k] is completely fine with it."

    "Fuck. . ."

    "I can barely hide my boner at this point."

    "I finish up my drink."

    show nkanade noutfit nex at right
    show maid neutral at left
    with moveinleft

    "[k] walks over with Yuuko behind her one last time to give me my check."

    $ nex = "smugtalk"
    
    k "Was your little refreshment good, Master~?"

    $ nex = "smug"

    "Her smirk is powerful..."

    $ nex = "smug"

    m "Y-Yeah. . . Really er. . . made me feel good."

    $ nex = "happytalkce"

    k "I guess my maid magic's already at work, huh?"

    $ nex = "grin"

    "I pay for my drink."

    "When I stand, [k] bows lightly again."

    $ nex = "happytalk"

    k "See you next time, Master."

    $ nex = "grin"

    "I gulp."

    m "R-Right."

    hide maid with moveoutleft
    show nkanade noutfit nex at center with move:
        subpixel True 
        ease 0.5 ypos 1.5 zoom 1.6 

    "[k] glances at Yuuko, who nods, then trots towards me."

    $ nex = "happytalk"

    k "I'm gonna be here for a while, so you don't have to wait for me."

    $ nex = "smugtalk"

    k "I'll text you some sexy shots if anything happens though~"

    $ nex = "smug"

    m "Y-You can at least wait for me to be around to see that for the first time."

    $ nex = "smugtalk"

    k "No promises~"

    $ nex = "happytalkce"

    k "See ya later, [m]!"

    $ nex = "grin"

    m ". . .Right."

    "I walk out of the cafe."

    scene bg city street with fade

    ". . . If anything happens, huh. . ."

    "What an exhilerating sentence."

    "Maybe next time there'll be something fun. . ."

    ". . . . . . . . ."

    ". . . . . ."

    ". . . ."

    #Scene change home.

    scene bg maidcafe with fade
    

    ## I feel like we can add the second day stuff here.

        ##CGs: Yuuko gets groped.

    ## Scene change to Kanade.

    show maidjob1 2-2 with fade

    k "Whew."

    show maidjob1 2-1

    "For a first day, this wasn't too bad."

    "Right now, she's taking a break from the hectic store floor."

    "[k] had gotten all the attention she was used to, but maybe a bit more."

    "When she was with [m], she could turn on the usual grin and teasing smile."

    "But without him? This felt like a job job."

    "She had to keep up with all of the orders, with all of the new customers rushing in, all on top of the guys ogling her."

    "Well, she didn't mind the last part."

    "But outside all of that, she felt awkward."

    "She knew she looked cute in her outfit, but all the stares felt different when this is supposed to be a job."

    "It was a bit of a tough adjustment to try to be more \"professional\" than what she's used to."

    "She checks her phone. Just a minute left on her break."

    show maidjob1 2-2

    k "Okay. Chin up [k]. Only a few hours left."
    $ nex = "neutral"

    hide maidjob1
    show nkanade noutfit nex at center 
    with dissolve

    "She pats her cheeks and exits the break room."

    "This is easy."

    "She can do this."

    "Yuuko, her de facto senpai at work, calls her over."

    show nkanade noutfit nex at right with move
    show maid neutral at left with moveinleft

    $ nex = "happytalk"

    k "Hm~? What's up?"

    $ nex = "neutral"

    show maid htalk

    "Yuuko" "We're getting into the later hours of the day, which means things are gonna be a bit more hectic."

    "Yuuko" "You still good to go?"

    show maid neutral
    $ nex = "happytalkce"

    k "Absolutely!"

    $ nex = "grin"

    scene bg maidcafe

    show nkanade noutfit nex at center

    with fade
    
    show nkanade noutfit nex at right with move 

    "The day goes on, and, just as Yuuko said, it gets even busier than before."

    "More guys coming in means more guys staring at her."

    $ nex = "neutral"

    show nkanade noutfit nex at left with move

    "Does it feel good?"

    "Damn right it does."

    "It'd be even better if [m] were here to tease about it, but she'll make do with just telling him about it later."

    show nkanade noutfit nex at right with move
    show maid neutral at slightr with moveinleft

    "[k] follows Yuuko closely as she moves to take a custom order from one of the customers."

    "Yuuko leans back on another booth and begins taking the order."

    "She internally pockets away the information she's hearing--the different way to style the coffee, the additions customers can make to their sweets. . ."

    show maid talk 

    "Yuuko" "Nnh. . . Will that be all sir?"

    play audio "Heartbeat.mp3"

    k "H-Hm?"

    "She looks up."

    show maidjob1 3-1 with dissolve

    "Yuuko is... getting felt up."

    "Right in front of her."

    "[k] has half the mind to say something, but the way Yuuko is taking this feels weird."

    "Like it's normal."

    "The man just casually runs his hand down the back of her thigh."

    "[k] unconsciously gulps."

    "Yuuko finishes taking the order, then glances back at her."

    hide maidjob1
    $ nex = "pensive"
    show nkanade noutfit nex at right
    show maid neutral at left
    with dissolve

    "There's a slight redness to her cheeks, but also a sneaky smile."

    "[k] silently follows Yuuko. She drops the order off to the kitchen, then pulls [k] to the side."

    $ nex = "talk"

    k "Yeah so, uh... You okay...? Or something?"

    $ nex = "neutral"

    show maid talk 

    "Yuuko" "Weird way to ask, [k]."

    show maid neutral

    "Her voice is casual, with a hint of playfulness that [k] herself usually wears."

    show maid htalk

    "Yuuko" "What did you think?"

    show maid neutral

    $ nex = "talk"

    k "I-I mean like... depends on how {i}you{/i} felt?"

    $ nex = "pensive"

    show maid htalk

    "Yuuko" "Oh, I'm fine."

    "Yuuko" "Okay, so like, you're mega cute. I've already said this."

    "Yuuko" "If you keep it up, you'll be super popular."

    "Yuuko" "So you should know that our cafe's a bit different than most."

    show maid neutral

    "Yuuko takes a pin off of her maid uniform and shows it off to [k]."

    show maid htalk

    "Yuuko" "See this? This is a bit of an \"extra\" service badge."

    "Yuuko" "And you being you, I bet you know what that means."

    show maid neutral

    "[k] gulps."

    $ nex = "talk"

    k "'Course I know. But like... is that for real? Seems a little..."

    $ nex = "pensive"

    show maid htalk

    "Yuuko" "It's super fine."

    "Yuuko" "We're maids, y'know? We're here to serve any masters coming through the door."

    "Yuuko" "Some of our girls super like the attention and get to have fun for free, according to them. Others don't really care but like getting paid more."

    "Yuuko" "Of course, you're free to decline, but-"

    show maid neutral
    $ nex = "talk"

    k "Oh, I'm interested, don't get me wrong."

    k "It's just something I gotta think about."

    k "Especially with my boyfriend, y'know. It's a bit... different."

    $ nex = "pensive"

    show maid htalk

    "Yuuko" "I get it. Don't worry though. Our girls and customers have tight lips. No one will know."

    show maid neutral

    "[k] pauses for a moment."

    "Oh, right. She often forgets some people don't know what her and [m]'s situation is like."

    "That'll change SUPER fast, maybe even tomorrow."

    "But first she wants to run it by him."

    "There's some things that are a bit strange about this, but..."

    "[k] being [k], she's a little excited."

    "She knows she teased [m] about it when she first got the job, but that was a joke."

    "But now that she knows this stuff happens for real..."

    play audio "Heartbeat.mp3"

    "Just imagining the look on [m]'s face when she gets felt up in front of him at work?"

    "It's scary, but fuck is it arousing."

    "But it really is tough to imagine to do this at what she perceives as a professional environment."

    "Unless she intends to be slutty later on of course."

    show maid htalk

    "Yuuko" "Ah, your shift's almost up."

    "Yuuko" "Offer's on the table, okay? It's also fine if you don't want to. We won't fire you or anything."

    show maid neutral

    "Yuuko smiles softly."

    show maid htalk

    "Yuuko" "But also don't forget what I said. You're super hot, so you'll rake in big bucks if you decide to do this."

    show maid neutral
    $ nex = "happytalk"

    k "Hm... Yep."

    k "I'll mull it over and tell you next time, okay?"

    k "Just a heads up though? That {i}does{/i} sound exciting~"

    $ nex = "neutral"

    stop music fadeout 3

    "With that, she changes in the locker room, and heads out the employee exit in the back."

    
    scene bg city street
    $ noutfit = "afternoon"
    show nkanade noutfit nex at center 
    with fade

    "Everyone stares at her as she walks down the street back home."

    "The usual thing. Right now she's free to do whatever she wants."

    "But at work? She can't help but feel a bit of reservation."

    "She shrugs. She'll just run it by [m]."

    "It's more exciting if he knows, anyway."

    ## Scene change.
    
    scene bg bedroom
    $ noutfit = "athome"
    with fade

    play music theme

    "A couple hours later, it's around evening."

    "Looks like she showered and changed already at her place."

    "[k] finally opens the door and stumbles forward, crashing onto the bed, right next to my legs."

    m "Ma'am?"

    show maidjob1 4-1 with dissolve

    k "Feet hurt. Owch."

    show maidjob1 4-2

    "She groans as she turns on her back, hair splayed."

    m "How was your first day?"

    show maidjob1 4-1

    k "Oh it was super fun! The outfit is sooo cute, the atmosphere is nice and cosy, and most of the customers are really sweet."

    k "And the ones not part of the most are fun in their own right to deal with."

    k "I'm just tiiired~ Six whole hours of work like that is stressful."

    show maidjob1 4-2

    m ". . .Pretty sure they might bump those hours the next time you work."

    show maidjob1 4-6

    k "Huh!? No way! Why?!"

    show maidjob1 4-7   

    m "Well because you're still training and learning."

    m "After you get your bearings, they'll throw you in the deep end probably."

    m "But that shouldn't be too hard for you. I know you can do it."

    show maidjob1 4-5

    k "Mmh. . . I know I can, but still."

    k "Haah, whatever."

    show maidjob1 4-4

    k "I'll deal. Cute fit equals happy [k]."

    show maidjob1 4-2

    "She stretches. For a moment, there's silence."

    show maidjob1 4-3

    "[k] turns with a grin on her face."

    show maidjob1 4-4

    k "And? What did {i}you{/i} think oh master~?"

    show maidjob1 4-3

    m ". . .I said as much earlier right?"

    m "That you were very cute."

    show maidjob1 4-4

    k "Yeah but the other thing."

    k "The thing my senpai said that defo turned you on."

    k "And the thing {i}I{/i} did that got me a few extra tips~"

    show maidjob1 4-3

    "She grins at me."

    m "It was. . . Hot."

    m "That outfit hides things but also accentuates everything so perfectly that I could hardly focus."

    m "And you'll be. . . serving guys wearing that."

    show maidjob1 4-9

    k "And \"serving\" guys, too."

    k "C'mon, don't lie. I know you wanna see that~"

    show maidjob1 4-8

    m "F-Fine I do, okay?"

    m "But I don't want. . . y'know. . . you to get fired for shit like that."

    m "...W-What?"

    show maidjob1 4-9

    k "Hehe, sooo~"

    k "Turns out, the cafe actually does have something like that."

    k "It's a bit of a \"special\" service some maids do."

    k "All you need is a cute little pin to let customers know you're available."

    show maidjob1 4-8

    play audio "Heartbeat.mp3"

    "Her grin deepens after saying that last word."

    m "F-For real?"

    show maidjob1 4-9

    k "Yep. Saw my coworker get groped right in front of me!"

    k "And judging by the way she was talking about it, I'm pretty sure that was pretty much nothing."

    k "A good part of me bets that there'll be legit sex involved at some point."

    k "So? What do you think?"

    k "Do you wanna see that for real~?"

    show maidjob1 4-8

    play audio "Heartbeat.mp3"

    m "U-Um..."

    m "W-What do you think, [k]?"

    show maidjob1 4-4

    k "Hmm~ If I'm gonna be real, it's a {i}little{/i} weird. I know we've been doing sex stuff, but adding money to it is a little strange."

    k "Especially if I'm in my cute uniform!"

    k "It's gonna be ruined by some guy's cum!"

    play audio "Heartbeat.mp3"

    show maidjob1 4-9

    k "Stop looking horny, idiot."

    show maidjob1 4-4

    k "Anyway. I think it'll be fun if you're into the idea."

    k "Sooo? What do you think? And don't answer with a question again or I'll smack you."

    show maidjob1 4-3

    menu:
        "Let her get a pin":

            show maidjob1 4-8
            m "I think it's fine."

            m "And it... It was pretty hot earlier when you flashed those other guys."

            m "I'm just a little worried about your safety."

            m "Like, what if things go too far and you lose your job?"

            show maidjob1 4-4

            k "Ehh it'll be fine. I bet I'd do so good, no guy would ever risk snitching so I can service them again."

            k "God you're so cute."

            show maidjob1 4-3

            m "I love you, y'know that?"

            show maidjob1 4-4

            k "Course you do~"

            show maidjob1 4-3

            "She crawls up and kisses me."

            show maidjob1 4-4

            k "Look forward to more of your sweet maid being defiled, Master~"


            $ MaidSmegs = True
        
        "Don't let her get a pin":
            m "Let's... I don't know. I'm not comfortable with that."

            show maidjob1 4-4

            k "Hmm, yeah. It is kinda weird isn't it?"

            show maidjob1 4-9

            k "But just know you're always free to change your mind~"

            show maidjob1 4-8

            m "R-Right."

            m "Just... I'm worried."

            "She crawls up and kisses me."

            show maidjob1 4-4

            k "God I love you."

            k "Well, at least you can just look forward to seeing more of your own cute maid, Master~"

            $ MaidSmegs = False
    

    show maidjob1 4-3

    $ renpy.end_replay()

    "After that, night falls, and the next day arrives. . ."

    jump daycycle







    # OUTLINE FIRST -- DEPRECATED 

    # What CGs do we want in here:

    # 1. New uniform pose, looking cute, looking confident

    # 2. How do we start this scenario. Leg touching? No, maybe more just casual flashing.

        # Panty shot. Cleavage shot. Taking a pic of undies.

        # Maybe some guy spills a drink on the table and makes her clean it.

        # And while she does, her titties move, and her skirt rides up.

        # Guys start staring. And the guy who spilled the drink touches her ass.

        # she blushes, but lets it go.

        # He grins and tells her to sign up for the VIP section of the Cafe.

        

    # Maybe be a bit bolder for some 