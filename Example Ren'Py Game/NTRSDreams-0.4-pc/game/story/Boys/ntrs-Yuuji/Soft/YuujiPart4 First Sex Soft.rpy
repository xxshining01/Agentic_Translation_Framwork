label Yuuji_First_Sex_Soft:

    if _in_replay:
        show screen Replayexit
        "Confident?"
        menu:
            "Yes":
                $ confidence += 1

            "No":
                $ lenience += 2
        "Allow Kissing?"
        menu:
            "Yes":
                $ AllowKiss = True
            "No":
                $ AllowKiss = False
        "Had first kiss?"
        menu:
            "Yes":
                $ FirstKissHappened = True
            "No":
                $ FirstKissHappened = False
        "Had first sex?"
        menu:
            "Yes":
                $ FirstSexHappened = True
            "No":
                $ FirstSexHappened = False
    $ FirstSexHappened = True


    #### THIS WAS A MISTAKE. WE ARE NOT DOING THIS FOR THE NEXT RUN. FUCK SPLIT FILES. FUCK THIS. IDIOT.
    
    $ noutfit = "Pink"
    $ nex = "neutral"
    scene bg street2 day
    show nkanade noutfit nex at right
    with fade
    play music "vibe2.mp3"
    "The next day. . ."

    "My heart is fucking pounding."

    "Yuuji."

    "Her ex."

    "The guy who kissed her first. The guy who touched her first."

    "The guy who saw her naked body first."

    "The guy she fled to when I hurt her."

    "And I'm asking her to fuck him in front of me."

    "This hurts."

    "And I'm fucking crazy for wanting this."

    "But [k]. She just looks normal. Like this isn't bothering her at all."

    "No, she's. . . She might look happier than normal."

    play audio "Heartbeat.mp3"

    "Deep breaths, [m]."

    "All of a sudden, she takes my hand and takes me towards the city."

    $ nex = "happytalk"

    k "Oh, look~! There he is."

    ##editing/copypaste

    show nyuuji smile at left with dissolve    

    $ nex = "grin"

    "We walk over to Yuuji, who's standing nonchalantly near a wall."

    "He, just like my girlfriend, manages to steal the attention of the girls around us."

    "Fuck."

    "Yuuji looks up at us. He smiles at [k]. A genuine one that really sells that he might be in love with her."

    show nyuuji pensive

    "And then at me. With disinterest, borderline anger."

    $ nex = "happytalk"

    k "Heya Yuuji. Thanks for comin' out here to meet."

    $ nex = "grin"

    show nyuuji htalk

    yu "No worries."

    show nyuuji smile

    "He glances at me one last time before looking at [k]."

    show nyuuji talk

    yu "So, listen. Are we being serious about this?"

    yu "You can't really expect me to believe this."

    yu "What part of \"my boyfriend wants to see you fuck me\" do you think makes any sense."

    show nyuuji pensive

    "I shoot a glare at [k]."

    m "You couldn't have made that any simpler, could you."

    $ nex = "smugtalk"

    k "Shh. It's fine."

    $ nex = "grin"

    "She giggles and shifts on her heels, smiling cutely at him."

    $ nex = "happytalk"

    k "I mean {i}exactly{/i} what I wrote."

    if YuujiFirst == False:

        k "You've heard the rumors right?"

        k "That I'm \"getting around\"."

        $ nex = "grin"

        "She grins."

        "Yuuji doesn't look happy hearing that, but he does nod."

        show nyuuji talk

        yu "I've heard, but I didn't want them to be real."

    else:

        k "This is kinda crazy because I've never done this before, but. . ."

        $ nex = "grin"

    show nyuuji pensive

    "Yuuji shakes his head."

    show nyuuji talk

    yu "Listen, [k], are things okay?"

    yu "Are you being forced to do this?"

    show nyuuji pensive
    $ nex = "happytalk"

    k "I'm fine. You can drop it Yuuji. I'm only doing the things I do because I love [m]."

    k "And as fucked as it sounds~"

    $ nex = "smug"

    "Her smirk deepens."

    $ nex = "smugtalk"

    k "I want you to fuck me because that's what my boyfriend wants."

    $ nex = "smug"

    "She glances at me."

    $ nex = "smugtalk"

    k "And well. . . Maybe I also finally got an excuse to see what you're like for real~"

    $ nex = "smug"

    "I gulp."

    show nyuuji talk

    $ nex = "grin"

    yu ". . . Is that so?"

    yu "You're not bullshitting me?"

    yu "This isn't some prank?"

    show nyuuji pensive

    $ nex = "happytalk"

    k "Nope. [m] wants this. And so do I."

    k "So are you in? Or are you gonna let me slip away again~?"

    $ nex = "grin"

    "There's a glint in his eyes now."

    show nyuuji smile

    "His grin turns predatory, which makes her body heat up."

    show nyuuji htalk

    yu "If you're so confident, then fine."

    $ nex = "neutral"

    show nyuuji smile

    "Yuuji looks at me."

    show nyuuji htalk

    yu "You might regret this."

    yu "Because believe me, I want [k] more than you do."

    show nyuuji smile

    "My body is completely stiff."

    m "A-And [k] wants me more than you want her."

    m "I won't regret it a bit."

    "My voice cracked at that."

    "I sounded pathetic."

    $ nex = "grin"

    "[k] simply grins at me with her usual smile."

    "Fuck."

    show nyuuji htalk

    yu "Sure, man. Anyway."

    show nyuuji smile

    "Yuuji turns and points behind him."

    show nyuuji htalk

    yu "Secret love hotel."

    yu "If you're so sure, then we might as well start."

    show nyuuji smile

    $ nex = "happytalkce" 
    
    show nkanade noutfit nex at pop

    k "Ooh~ Let's go~!"

    "[k] smiles happily as she leads the way."

    hide nkanade noutfit nex
    hide nyuuji
    with dissolve

    play audio "Heartbeat.mp3"

    stop music fadeout 1.3

    "This is it."

    "In just a few minutes. . ."

    "[k] will get fucked by her ex-boyfriend."

    #scene bg love hotel with fade

    scene black with fade

    ". . ."   

    ". . . . ."

    show yuu1 1-1 with fade

    play music "sex3.mp3"

    play audio "HeartbeatMultiple.mp3"

    "Now. . . the three of us are in a hotel room. My heart is pounding harder than it's ever done before."
    
    "I almost feel sick, actually. My body's cold. My throat feels like it's going to split open."

    "And. . . Yuuji's expression. The way he's looking at her. I. . . I can't tell. At all."
    
    "It looks like he's burning with lust, but there's also a hint of affection in there too. . . Did he really love her? Or was he just after her sexy fucking body. . .?"

    "And [k]. . . Her face is burning bright red. Her body is trembling, her heavy breathing making her chest bounce a bit slightly."

    show yuu1 1-2
    
    "She glances at me. . . a lot. She bites her lip a couple times in a single moment, glancing at Yuuji, then back at me."

    "And she's. . . grinning. She rubs her thighs together and looks over my trembling body with excitement."

    show yuu1 1-3

    k "[m]~" 

    show yuu1 1-2
    
    "Her voice is sickly sweet. Something I actually don't hear from her often."

    m "Y-Yes. . . [k]. . .?"

    show yuu1 1-3

    k "Are you reaaally sure~? I. . . really {i}was{/i} Yuuji's y'know?"

    "My cock twitches. My feet go cold."

    # Segs1 2

    show yuu1 2-1 with dissolve

    "She walks closer to him, her hips swaying gently. "

    "Fuck her. She's teasing me too much."

    "And despite the pain in my heart, I fucking love it."

    m "I'm. . . I'm sure. . ."

    "She keeps that same smile on her face, and then she turns to Yuuji. "

    # Segs1 3

    show yuu1 3-1 with dissolve ##Fix short sleeves in photoshop, currently busy with X4.

    "She puts a hand on his chest, her fingers brushing against the buttons on his polo. He lifts his hands, but then keeps them at his side, wanting to follow the rules we set up."

    play audio "Heartbeat.mp3"

    "This is terrifying. This is exhilerating. I hate this. I love this."

    show yuu1 3-2

    k "What about you, Yuuji~" 

    show yuu1 3-1

    "She whispers. The voice usually saved for me. The voice. . . The voice he must've heard before me."

    "She then reaches out and touches his hand, giving him permission to touch her."

    # Segs1 4

    show yuu1 4-1 with dissolve

    "His hands, bigger and rougher than mine, lift and rest on her hips. She moans softly, glancing at me quickly before looking back at him."

    yu "I've never been more sure of anything else in my life. I'll show you what you've been missing since you left me."

    "His words are engineered to hurt not just me, but [k] as well. I don't know what he's getting at, but just this image alone is enough to drive me insane."

    show yuu1 4-2

    k "Heh~ Is that so?"

    show yuu1 4-1

    "Her voice tells me she knows exactly what she wants."

    show yuu1 4-2

    k "Then. . . show me, Yuuji~ Show my boyfriend what he didn't have~"
    ### Change this to match CGs

    "His hands move slowly. He grips her hips tighter, making a soft gasp escape from her lips."

    show yuu1 5-1 with dissolve
    
    "[k] returns the favor and rubs her hands against his chest."

    show yuu1 5-2

    k "Mmh. . . I-It's. . . kind of stupid you have such big hands, Yuuji."

    show yuu1 5-1

    "She's serious. She can't lie about the flush on her face. "

    show yuu1 5-2

    k "Nhaa~ I really want to see what you can do with them again~"

    play audio "Heartbeat.mp3"

    show yuu1 5-1

    "I blink faster. Did she. . . did she even glance at me? I can't tell anymore. "

    yu "You're so beautiful, [k]."

    # Segs1 6

    show yuu1 6-1 with dissolve

    "His voice is smooth, hands moving upward, tracing the lines on her stomach with his thumbs. She uses her other arm to hold onto him and stabilize herself. "

    k "T-That's. . . That's cheating."

    yu "Why?"

    k "B-Because. . . [m] is watching. . ."

    yu "What difference does that make? That's exactly what he wants isn't it?"

    "He looks up at me, his eyes dark."

    yu "I bet he loves listening to you get turned on like this."

    # Segs1 7

    show yuu1 7-1 with dissolve

    "One of his hands lift up and then hold her chin gently. [k]'s chest rises slowly. She sneaks a few glances at me. "

    "I-I can't tell the expression on her face. "

    "Is she uneasy? Nervous? O-Or is she stupidly aroused. . .?"

    show yuu1 7-2

    k "Maybe he does. . ."

    if AllowKiss and lenience >= 2:

        $ rngnumber = renpy.random.randint(1, 2)

        #Kiss
        if rngnumber == 1:

            if YuujiFirst:
                $ FirstKiss = "Yuuji"
                $ FirstKissHappened = True

            
            show yuu1 7-3
            "Her eyes flutter, and offers me a confident. . . but also shy smile."
            
            jump .FirstKiss

        elif rngnumber == 2:

            show yuu1 7-3

            "She offers me a confident, but also shy smile."

            show yuu1 7-1

            "She turns to him, almost. . . like she's going to kiss him again."

            "But she stops herself, and puts a finger to his lips."

            "Shit. Fuck."

            show yuu1 7-4

            k "Sorry, Yuuji~ Not yet."

            jump .SkipKiss
    
    elif AllowKiss and confidence >= 1:

        show yuu1 7-2

        k "W-What should I do, [k]~?"

        m "Do you. . . want him to?"

        "She winces a bit with a blush, and looks away."

        show yuu1 7-3

        k "Dunno~?"

        menu:
            
            "Tell her she can kiss him":

                m "If you want to. . . you can. . ."

                show yuu1 7-2

                k ". . .Really?"

                m "Y-Yeah."

                show yuu1 7-3

                "She grins at me."

                k "I see~"

                jump .FirstKiss
            
            "Tell her she can't kiss him":

                m "T-Then don't."

                k "Aww~ You sure. . .?"

                m "Yes."

                k "Nnh."

                "Despite the poutiness in her voice, she smiles at me, then Yuuji."

                k "You heard him Yuuji~ No kissing~ Yet~"

                jump .SkipKiss

    label .FirstKiss:
        
    show yuu1 7-4            

    k "Then. . . I guess I should enjoy it too, shouldn't I?"

    "She stands on her toes to get closer to his face. Her hand presses against his chest."

    k "Kiss me, Yuuji. Remind me about my first kiss~"

    "Fuck. Fuck. Fuck."

    "He grins at her like he won. He leans down and then presses his lips against hers."

    show yuu1 8-2 with dissolve

    "Her eyes shut nervously. She grips onto his shirt even tighter, pressing a bit into him to deepen the kiss."

    "I can't take this."

    "The way she seems so eager to kiss her ex. The way his hands have wrapped around her waist to pull her flush against him."

    "The kiss is soft at first. . . but then becomes more. . . passionate. "

    show yuu1 8-1

    "[k]'s eyes flutter open for a moment as her tongue dances with his."

    k "Mmnh. . . fuck. . . Yuuji. . ."

    show yuu1 8-2

    "She closes her eyes again and kisses him deeper."

    yu "Still gorgeous."

    k "I-I'm not." 

    "Her voice is shaky."

    yu "You are."

    yu "And still as hot as ever."

    show yuu1 8-3

    k "Y-Yuuji-!"

    "Before she can say anymore, he deepens the kiss further."

    "Holy fuck!!!"

    "She's letting it happen. He's dominating her."

    "Once the kiss separates again, her eyes seem hazy."

    label .SkipKiss:

    # Segs1 9
    ## Variations: looking at viewer awkward smile

    show yuu1 9-1 with dissolve

    "She wordlessly takes his shirt off as well. Once it slips off, it reveals his chiseled body."
    
    "Perfectly toned abs, smooth skin. . . I-It's not like I'm lacking, but seeing the. . . difference. . . is. . ."

    show yuu1 9-2

    k "Nnhg. . . Yuuji~"

    show yuu1 9-1

    "My legs close shut."

    yu "You missed this, didn't you?"

    "He grabs her wrist and makes her touch his body. She bites her lip. Her fingers trace lines over his abs."

    show yuu1 9-2

    k "I did. A lot. . ."

    show yuu1 9-1

    yu "Good. Now get on your knees. Let's do this properly this time."

    "She gulps, loud enough for me to hear."

    "Then she glances at me again."

    show yuu1 9-3

    k "S-Sorry, [m]. I'm gonna be. . . busy for a bit."

    # Segs1 10

    show yuu1 10-1 with dissolve

    "When she sees me nods, she grins at me again, then obediently gets on her knees in front of him."

    "He undoes his belt quickly, then lowers his pants."

    "[k] squirms, her thighs rubbing together in anticipation for something she hasn't seen in months."

    # Segs1 11

    show yuu1 11-1 with dissolve

    "Her eyes darken as he stands closer to her, his boxers the only thing left between her and his cock."

    yu "Take it off."
    
    show yuu1 11-2 

    "She looks up at him, then at me. . . Then back at him."
    
    show yuu1 11-1 

    "She keeps her eyes locked with his as her fingers reach up and playfully tease the waistband on his underwear. "

    "And then she pulls it down slowly."

    "Just slow enough that his cock doesn't slap her in the face."

    "She knows it would. Of course she would. She did this before."
    
    "But did she. . . remember so well because she missed it so much. . .?"

    show yuu1 12-1 with dissolve

    "And then, it's released."

    "A cock fitting someone like him."    

    # Segs1 12

    show yuu1 12-2


    "[k]'s breathing grows rougher as she stares up at it. Long. Hard. Thick. Veiny. It's something I'm not."

    m "[k]-!"

    "I didn't even realize I spoke."

    k "Nhaaa~ This. . . This is so different. . ."

    "She whispers as she admires it."

        # show yuu1 12-1

        # k "[m]- Do you, nnh, d-do you see it?"

        # k "Yuuji's thick and hard cock~"

        # "Her voice drips with arousal."

        # "She then looks at me for real."

    show yuu1 12-5

        # ALso save this

    k "What do you think, [m]? Is this what you wanted?"

    show yuu1 12-4

    # Segs1 12 -- Grab pp variation
    
    m "Y-Yeah. . . Yeah it is. . ."

    show yuu1 12-3 with dissolve

    "She reaches up to touch his cock. One. . . two. . . three. . . her slender fingers wrap around it one by one like a show."

        # "I can't speak."

        # "I can't stand the look on her face."

    show yuu1 12-6
    

    "She smiles at me, softer this time."

    yu "[k]. . . You know what to do."

    "His voice is commanding, yet waiting."

        ## This is for harder version

        # k "I-I uh. . . Y-Yeah."

        # "Her own voice is shaky, her breath hot."

    ### \/ SAVE THIS DIALOGUE FOR THE OTHER VERSION OF THIS SCENE

    show yuu1 12-7

    k "Mmh~ I know {i}exactly{/i} what to do. But I want to hear it out of my love love's mouth."

    k "What should I do baby?"

    k "Should we keep going? Because soon this looong and thick cock is going to be in your girlfriend's mouth~"

    show yuu1 12-8

    "Her grin turns near wicked when she sees me squrim in my chair. My breathing is ragged already, even though they haven't done anything."

    show yuu1 12-7

    k "I want to hear it from your mouth [m]~ Give me permission."

    show yuu1 12-8

    "My mouth flaps open and closed."

    show yuu1 12-7

    k "Or I'll do it anyway~"

    show yuu1 12-8

    m "Do it, [k]! Please!"

    show yuu1 12-7

    k "Hehe~ If you say so~"

    show yuu1 12-3

    if YuujiFirst == False:

        "Her fingers immediately start pumping his cock with a familiarity she hasn't shown the other guys."
    
    "Her fingers naturally curve when they move in the direction that makes Yuuji groan."

    "She herself moans softly as she works his cock, her eyes glued to his."

    "And then. . . she does it."

    # Segs1 13

    show yuu1 13-1 with dissolve

    "She lifts her head and lowers his cock. Her half-lidded eyes flutter again as she opens her mouth. Her tongue hangs out of her mouth. . ."

    "And then. . . she licks the tip."

    k "Nnh, fuck. . . So good. . ." 
    
    "She whispers. It's like she didn't want me to hear it, but the grin on her face tells me otherwise."

    "Yuuji puts a hand on her head and runs his fingers through her soft hair."

    "She rubs his cock more, and then tilts her head to lick his shaft. "

    show yuu1 13-3

    k "Nnh. . . So fucking. . . big. . . Yuuji. . ."
    
    "Her tongue runs along a vein on the underside of his cock. "

    k "Nnh. . . mmh. . . Nng. . . God. . ."
    
    "Her hand moves quick. Her wrist moves smoothly and naturally. "

    k "Why do you have to taste so. . . Nnh, fuck. . ."

    show yuu1 13-2

    "She then. . . kisses his cock. Yuuji smiles down at her."

    yu "Do it."
    
    "His voice is deep."

    # Segs1 14

    show yuu1 14-1 with dissolve

    "She nods. . . And then opens her mouth. . . One inch. . . Two. . . Three. . . Four, five. . . It can barely fit. "

    play sound "bj.ogg"

    "And then. . . she sucks it."

    k "Mmh-! Nnhg~ NNha, haa, haaa, mmhh~"

    "She pauses to catch her breath once in a while. But when she does she does it with a smile. I can't take hearing her voice. I feel like I'm gonna cum at any moment."

    "I can't stand the way she's looking at her ex."

    "But I wanted this. I still want it."

    "Her head bobs slowly as she takes in his girth."

    show yuu1 14-2

    k "Nnh, mmmh, nnhk, mmmmmhk, nhaaaa~"

    k "G-God, mmmmmf~ mmmmh, nnhg, nhhh, haaaa. . ."

    k "Nnngk, hhhhk, mmh, mmmmf~"

    "She just moves."

    "She does nothing else."

    "It's like. . . his cock is the only thing she can think about.."

    "Her eyes glaze as she can barely fit it in her mouth."

    if YuujiFirst == False:

        "Usually by now she'd be teasing the other guy."

        "Make him blush or something."

        "But not now."

    "[k] is fully focused on serving the man in front of her."

    show yuu1 14-1

    "Her legs tremble and. . . there's a string of juice dripping from her panties."

    "And Yuuji. . . He's just grinning. He runs his fingers through her hair, which makes her tremble just a little more."

    yu "Miss it that much, [k]?"

    "She forces herself down a little more, practically choking herself."

    show yuu1 14-2

    k "Nnh-! {i}*cough*{/i}. S-Shut up."

    k "It's. . . haaa~"

    k "I-It's just. . . good, okay?"

    "[k] focuses on servicing him, her eyes rolling back ever so slightly."

    play audio "Heartbeat.mp3"

    "She doesn't even touch herself, and yet her body continues trembling."

    "This is different."

    k "Nnnhk, mmh, mmmfh, mmh, nnnh . . ."

    "She's never. . ."

    "She's never done that with me before."

    "She'd be smiling, or playfully teasing me."

    "Blowjobs are usually nothing for her."

    "But this. . .?"

    k "Haaaaaaaaaaaaaa~"

    "Just sucking him off is enough to get her this horny. . ."

    k "Seriously so fucking good~"

    show yuu1 14-1

    "Despite her curt words, she continues to take him in her mouth."

    yu "Really? Then let's get to the good part already."

    k "Haaa, haaaa, haaa~ A-Already?"

    stop sound

    yu "Come on. Get on the bed."

    "[k] gasps for air just a little more before standing up."

    "She glances back at me and smiles."

    "That's. . ."

    "That's not like her usual grins."

    "She. . . She must've really liked that."

    # "I-I know she's pretending. But she. . . she must've really liked that."

    "She then moves towards the bed and gets on it."

    # Segs1 15 -- Add panty variant for later take off

    show yuu1 15-1 with dissolve

    "She moves quickly. Normally she'd try to act seductive. Give a little swing in her hips."

    "But. . . No. Not this time."

    "She's moving like she doesn't care about the teasing."

    "She. . . she just wants {i}him{/i}."

    "Yuuji knows this."

    "Once she's on the bed, she lies back down on it and hesitantly spreads her legs open."

    yu "Come on, now. Take them off, [k]. Show how wet you are."

    "Her breathing grows even more ragged."

    "She pulls on the sides of her panties for a moment. . ."

    "Before slipping them off."

    show yuu1 15-2 with dissolve

    "Her skin is flushed red. A trail of juice spreads thin, connecting between her panties and her dripping wet pussy."

    "She flinches and tries to shut her legs a bit."

    # k "N-No. I-I. . . Fuck. I've never-"

    # yu "I left a good impression when we were dating, didn't I?"

    # k "N-No-! I-I mean. . . I mean. . . I-I just think we're compatible. Or something. R-Right?"

    # "I can't tell."

    # "I can't tell already."

    # "I'm losing my mind."

    # Segs1 16

    show yuu1 15-3

    k "Y-Yeah~ S-So what?"

    show yuu1 15-2

    yu "Guess I left a good impression the last time we did something like this, huh?"

    show yuu1 15-5

    k "Nnh~ M-Maybe?"

    "Yuuji finally gets on the bed and towers over her."

    show yuu1 16-1 with dissolve

    "She seems so much smaller under him than anyone else."

    "Her lips quiver as he positions himself to enter her."

    "Yuuji's grin is wide."

    "He straightens his back and lets his raw cock rest against her."

    show yuu1 16-2

    k "Haa, haaaa, shit. . ."

    k "It's so. . . big. . ."

    show yuu1 16-3

    "Yuuji stays there, and doesn't do anything."

    "[k] gulps, her hips almost moving to start grinding against him."

    show yuu1 16-2

    k "Nhaa, f-fuck. . . Y-Yuuji-"

    show yuu1 16-3

    yu "Yes, [k]?"

    show yuu1 16-2

    k "Haa, haaaa, haaa I-I. . . I. . ."

    show yuu1 16-3

    yu "Mhm?"

    "She breathes harder and harder and starts squirming."

    show yuu1 16-2

    k "W-Why are you taking so long?"

    show yuu1 16-3

    yu "What was that, [k]?"
    
    show yuu1 16-2

    k "I-I said why aren't you doing anything!?"

    show yuu1 16-3

    yu "You want me to do something, [k]?"

    show yuu1 16-2

    k "D-Duh, idiot! W-We're supposed to have sex!"

    show yuu1 16-3

    "Yuuji grins and refuses to move."

    yu "Beg."

    show yuu1 16-2

    k "W-What?"

    show yuu1 16-3

    yu "Beg for it."

    show yuu1 16-2

    k "I-I. . ."

    k "P-Please."

    show yuu1 16-4

    "Finally, somehow, she glances at me. Her eyes are completely filled with lust."

    "Is she looking at me because she's asking for permission? Or does she want to see the look on my face seeing her tremble like this."

    "He waits for her. Clearly it wasn't enough."

    show yuu1 16-2

    k "Y-Yuuji. Please. Fuck me."

    show yuu1 16-3

    "Silence, again."

    show yuu1 16-2

    k "Yuuji~ Nhaa, haaa, p-please. Fuck me already."

    show yuu1 16-3

    yu "Say you want my cock."

    show yuu1 16-2

    k "I want your cock! Please!"

    # Segs1 17

    show yuu1 17-3 with dissolve

    "[k]. . .! ! !" with vpunch

    "He changes position and angles his massive cock."

    "He presses the tip against her entrance."

    "He threatens to penetrate her, completely raw."

    "W-Wait. Wait what?"

    "W-Why isn't she saying anything."

    show yuu1 17-4

    "[k]'s squirming, begging him to keep going."

    "No-!"

    m "Condom!"

    show yuu1 17-2

    "I shout that without thinking."

    "Yuuji glares at me, since I've completely ruined the moment."

    # Segs1 17 variants with different facial expressions

        ### Scene for Hard version

        # k "Nnf, w-why. . .?"

        # play audio "Heartbeat.mp3"

        # m "Huh. . .?"

        # "[k] doesn't say any more."

        # "She just continues to breathe heavily."

        # yu "Right?"

        # "Yuuji's grin tears me apart."

        # yu "You're arleady doing so much for him."

        # yu "So why can't you have some fun on your own?"

        # "[k]'s blush deepens and she squirms."

        # k "Nnh~ A-Are you sure, [m]?"

        # m "Y-Yes, yes, I'm sure. T-That's what we promised, right?!"

        # "[k] only breathes harder."

        # k "Haa, haaa, f-fine."

        # "[k]. . . I-is this part of the act?"

        # "T-This has to be right?"

        # "She almost reluctantly grabs a condom from the stand next to the bed and sheepishly hands it to Yuuji."

        # "He scoffs."

        # yu "Well, even with this thing on, it's gonna feel much better than whatever he has."

    "[k] on the other hand. . ."

    "Simply still breathes heavy."

    "But she reaches towards the night stand next to her and pulls out a condom."

    show yuu1 17-6

    k "P-Put it on. O-Or we're not doing it."

    show yuu1 17-7

    yu "You don't sound convinced of that."

    show yuu1 17-6

    k "I-I'm serious. I-I don't care how good it'll feel. If [m] wants you to use a condom, you use it."

    show yuu1 17-7

    "Yuuji thinks for a moment."

    "Then he asks a question no one else has."

    yu "But what do {i}you{/i} want [k]?"

    yu "I know you don't want some second-rate sex."

    yu "Be for real. I know you-"

    show yuu1 17-6

    play audio "Heartbeat.mp3"

    k "Put the condom on or I'm kicking you out, Yuuji."

    show yuu1 17-7

    "Yuuji and I pause for a moment. . ."

    "But then. . ."

    "My cock gets even harder."

    "And Yuuji grins."

    yu "Alright."

    "He rips the condom's package open and quickly rolls it down on his cock."

    show yuu1 17-8 with dissolve

    "[k] fully turns red once more. Her haggard breathing returns."

    yu "A condom's the only thing stopping this, huh? Not the fact that your ex is gonna fuck you in front of your boyfriend?"

    k "Y-Yes. Is that a problem?"

    show yuu1 17-9

    yu "Nope~"

    "Yuuji pulls his hips back lightly. His cock is pressed just against her entrance."

    show yuu1 17-8

    k "Haaaa, haaaa, haaaaaa. . ."

    "It's thicker than anything else she's seen."

    if FirstSexHappened:

        "I've never seen her so turned on for other guys."

        "A-And. . . Maybe not even for me."

    else:

        "I've never... seen her so turned on."

        "A-At least it looks like it...?"

    yu "This'll do for now, then. Are you ready, [k]?"

    k "I-I. . ."

    show yuu1 17-9
    "She glances at me."


    "Then, she turns on her teasing grin."
    
    ### We're gonna add a part here with the pov handholding. Gotta change the CG too. Also there is a part where she lets go because of how good it feels.

    k "L-Last chance [m]~"

    k "Yuuji's gonna fuck me now~"

    play audio "Heartbeat.mp3"

    menu:

        "Do it, [k].":
            m "D-Do it, [k]."

    show yuu1 17-10
    
    "She nods nervously, then looks at him."

    show yuu1 17-8

    k "I-I'm ready."

    "Yuuji nods, then. . ."

    "He grabs her hips lightly."

    show yuu1 17-10

    "[k] winces as he starts pushing in."

    "Her eyes widen immediately as just the head penetrates her."

    show yuu1 17-8

    k "W-W-Wait!"

    k "H-Haa, g-give me a second."

    m "[k]-?"

    k "[m]- I. . . I-It's a lot. Sorry. "

    show yuu1 17-10

    yu "Don't worry."

    "He surprisingly listened to her, since he's not moving."

    show yuu1 17-8

    k "Haaa, haaaaa, nnh, mhaaaah."

    k "[m]- haa, haa. . ."

    "I stare in awe at the sight."

    k "O-Okay."

    k "Nnh. . . K-Keep going."

    "Yuuji moves his hands and spreads her legs open a little more as he slowly starts moving his hips forward."

    k "F-Fuck, FUCK!" with vpunch

    k "W-Why is this-? S-Shit-"

    k "Nnnh, haaa, haaaa, I-I'm fine. Keep going."

    show yuu1 18-1 with dissolve 

    play sound "pen.ogg"

    "In one swift motion, Yuuji fully penetrates her."

    "Her hand flies out toward me and finds mine." with vpunch

    "She grabs my hand tightly. Fuck, her skin is so fucking hot."

    "Her other hand flies and grabs the back of her pillow."

    "She blinks rapidly."

    "[k] keeps gasping for air, looking up at Yuuji with lustful eyes."

    "And then he moves."

    show yuu1 18-2 

    k "J-Just. . . M-Move slowlyy{nw}"
    
    show yuu1 18-3 with vpunch

    extend "YYY~! ! !"

    play audio "plap.ogg" loop

    show yuu1 18-4

    k "NNNH~! FUCK~! ! !"

    show yuu1 18-1

    "Yuuji lifts one of her legs, his hand gripping her thigh tightly."

    "[k] breath grows deeper and heavier."

    show yuu1 18-2

    k "I- I said-! Nnh~! S-Shit. . . Haa, haaaa. . ."

    "She squirms so much that her shirt rides up a bit, exposing one of her soft gorgeous tits."

    "Yuuji looks down on her with a grin."

    "And without waiting, Yuuji rocks his hips slowly. He pushes in, then out."

    "Every small movement he does. . ."

    show yuu1 18-actual6

    k "Nhaa~! Y-Yuuji, w-wait, I-I can't-!"

    k "T-This is-! N-Nhh~ NHah. . . haaah. . . haaaa~! Oh my fucking god, Y-Yuuji, nnh~"
    
    show yuu1 18-5

    "Her body trembles as he continues thrusting inside her."

    "Her grasp on my hand tightens painfully."

    "Fuck, fuck, fuck-!"

    if YuujiFirst:

        "Other men at this point would have lost their minds."

        "They'd start speeding up to prove they're the best."

        "Or out of pure excitement from getting to fuck [k]."
    
    else:

        "If I heard her moan like that I wouldn't last even a minute."

        "I'd try to slow down and barely move to stop myself from fucking cumming."

    "But Yuuji is different."

    "He doesn't move fast, but neither is he pacing himself carefully."

    "He thrusts once."

    show yuu1 18-actual6

    k "Haaaaah, p-please. I-I-"

    show yuu1 18-5

    "And then he pulls back."

    show yuu1 18-actual6

    k "Haah, haaah, haaah, n-no- W-Wait- M-My body's-"

    show yuu1 18-5

    m "[k]-?"

    show yuu1 18-actual6

    k "Nhaaa, haa, haaaa, I-I-"

    k "Nnh, haa, s-sorry, [m], haaaa, I-I can't-"

    show yuu1 18-5

    "And he keeps doing it."

    "So excrutiatingly slowly that it's terrifying."

    "Her nails dig into my skin now."

    show yuu1 18-actual6

    k "W-Why does this, haaa, feel so fucking- nnh~! good~ ♡ ♡ ♡?!"

    show yuu1 18-5

    yu "It does doesn't it?"

    "He grins as he lifts one of his hands."

    show yuu1 18-6 with dissolve

    "He caresses her soft breast, his fingers digging into her flushed skin. His thumb brushes against her nipple."

    k "H-Holy shit. . . Haaa, haaaa. . ."

    show yuu1 18-actual7

    "[k] does her best to put on a brave face."

    "But the sheer pleasure she's feeling is enough to make her crack."

    "Her eyes are half open."

    yu "No one else can treat you this way, [k]."

    "He shifts ever so slightly that [k] winces from the barest hint of more pleasure."

    show yuu1 18-6

    "He squeezes her thigh against his chest tighter."

    "Her moans, void of any seduction and teasing, hit him like a hot breath."

    "He grins."

    yu "You're looking sexy, [k]."

    show yuu1 18-actual7

    yu "How's my cock?"

    "He changes the angle of his thrusting."

    "Her hand trembles. I try to keep holding on, but. . ."

    show yuu1 18-6

    k "Mmmh~ Fuck. . ."

    k "I-It's- Nnh~! I-It's. . . It's nothing-"

    "A sharp thrust."

    k "NnnnGH~!" with vpunch

    show yuu1 18-7 with dissolve

    "She lets go of my hand and throws it behind her head."

    k "Fuuuck~ Haa, haaaa, it's good. It's {i}really{/i} good~"

    "Yuuji pumps again. [k] winces, her legs falling back to the bed after growing weak."

    k "I-I don't get it. Why does it have to be you that-"

    yu "You know why."

    yu "Because I'm the only one that you deserve."

    "He leans in to kiss her."

    ##CG changes if kiss

    ## Change this to make it more in line with the rest of the cuckiness
    
    # i think we'll do a thing where she "breaks the rule" for the first time. If youre pretensing anyways, it makes sense. Give the variable options, no kiss promise gets broken. No, wait, actuslly make her super hesitsnt thst she wants to accept the kidd but doesnt.

    if AllowKiss and lenience >= 2:

        $ rngnumber = renpy.random.randint(1, 2)

        if rngnumber == 1:

            $ YuujiKissFirstSceneHappened = True            

            "[k] glances at me for only a split second. . ."

            "Before turning to him and accepting his kiss."

            k "Nnh~ Mmh, nnhaa, Y-Yuuji~"

            show yuu1 20-2 with dissolve

            "Her arms wrap around his neck, pulling him deeper into the kiss."

            k "Mmh, mmmh, nhhh, haa, mmh~"

            "Yuuhji's stoppped thrusting."

            "They're just. . . They're just kissing."

            "Their tongues are out, swapping spit."

            "She's. . . She's really taking it."

            k "Nnh, fuck. . ."

            "Her eyes glaze over as they separate."

            "Yuuji grins."

            yu "Looks like you missed that, [k]~"

            "Fuck, fuck, fuck, I don't know anymore. This hurts but SHIT she looks so fucking hot-!" with vpunch

            $ FirstKiss = "Yuuji"

        if rngnumber == 2:

            "[k] glances at me for a split second."

            "For a moment it looks like she'll accept him. . ."

            "But then. . ."

            k "N-Nngh. . . S-Sorry, Yuuji~"

            "She smirks at him, albeit weakly."

            k "No kissing today."

            yu ". . . You sure?"

            "[k] glances at me again and smiles."

            k "Yep~ I'm sure."

            ". . . Fuck. I love her so fucking much."

            "Yuuji looks disappointed, but he listens to her."

            #k "Haa, haaa, haaa. . ."

            #k "I-I-"

            #"She glances at me, then at Yuuji."

            if YuujiKissFirstSceneHappened:

                k "N-Not again. Not like this. Because I. . . I think something bad will happen if we, nnha, k-kiss like this."

                k "Sorry."
            else:
                k "N-Not yet. I. . . I think something bad will happen if we kiss for the first time like this"

                k "I-I don't think I'll be the same."

            "Yuuji's eyes narrow before ultimately sighing."

            yu "Fine, fine. Next time."

    elif AllowKiss and confidence >= 1:

        "For a split second it looks like she'll accept his kiss."

        "But then she stops herself and looks at me."

        "E-Even now, she's asking for permission."

        ". . . Even if she looks like she really wants to."

        menu:
            "Let her do it":


                m "G-Go ahead, [k]."

                m "You can kiss him."

                "Her eyes widen slightly for a brief moment before turning into her usual teasing grin."

                #"Without hesitation, she kisses him."

                #k "Mmmfh, mmh, nnhh-!"

                k "No take backsies~"

                "She looks back into his eyes and lifts her hand to caress his cheek."

                "Shit. Shit. Shit."

                "Pausing for a brief moment, she glances at me one last time before. . ."

                k "Mmf~"

                show yuu1 20-2 with dissolve

                "She kisses him."

                "It's soft first. It's almost like Yuuji is surprised she's doing it."

                "But then, he stops thrusting and fully embraces the moment."

                k "Nnh, haa, mmh, mmmh, mmmf~"

                "The kiss is intimate."

                if YuujiKissFirstSceneHappened:

                    "It's so much different than earlier."
                    
                    "It's like. . . It's like a lover's kiss. . ."
                
                else:

                    "This. . . This must've been what their. . . first kiss was like."

                k "Nhaaa~ S-shit~"

                "[k]'s eyes glaze over. She wraps her arms around his neck to pull him deeper in."

                yu "Fuck, [k]."

                k "Nhaa, I-I can't help it~"

                k "Especially when my boyfriend wants this as much as I do~"

                "SHIT."

                "My cock trembles under my clothes."

                yu "You missed this that much huh~?"

                k "Nhha. . . "

                k ". . ."

                k "Yeah"

                "They kiss again, their tongues dancing together."

                "[k]'s fingers tremble as she grips the sheets."

                k "Mmh~ So good~"

                yu ". . . Fuck."

                $ FirstKiss = "Yuuji"
                $ YuujiKissFirstSceneHappened = True

            "Don't let her do it":
                m "Y-You can't, [k]."

                m "Don't kiss him."

                "[k] smirks at me, then looks to Yuuji."

                k "Nnh~ S-Sorry, Yuuji~ My boyfriend said no~"

                #k "F-Fine. . . S-Sorry, Yuuji~ "

                yu "Tsk. . . Fine."
    
    else:

        k "N-No, Yuuji."

        k "No kissing."

        yu "Tsk. . . Fine."

    stop sound
    
    "Yuuji pulls back and straightens his back."

    ## CG change

    ########REDO THE NINETEENS

    "He leans in and practically pins her to the bed."

    show yuu1 19-1 with dissolve

    "[k]'s eyes go wide."

    k "Y-Yuuji?"

    show yuu1 19-2

    yu "I think it's time."

    yu "C'mon [k]. I'm barely doing anything."

    "He grins."

    yu "So let me have some fun, too."

    show yuu1 19-1

    k "H-Huh?"

    "Yuuji thrusts once more."

    play sound "plap.ogg" loop

    show yuu1 19-3 with vpunch

    k "NNh-!! S-Shit-! Y-Yuu-"

    "But unlike before. . ."

    show yuu1 19-5

    k "FUCK! Haa, haa, haaa♡, haa, nnh♡, nngh♡-!"

    "His slower pace is gone."

    "Instead-"

    show yuu1 19-4

    k "Shit, shit, shit ♡ ♡ ♡, ha, haa, haaa, Y-YuuJI~!"

    k "Nhaa, f-fuck, fuck!"

    "The bed shakes under them."

    show yuu1 19-6

    k "Y-Yuuji-! Nhaa, haa, haaaa, haaa~" with vpunch

    "Her voice is sickeningly sweet."

    "She braces herself against his broad shoulders."

    "Every thrust sends shivers down her spine. Her hair stands on end."

    show yuu1 19-5

    k "Oh my- SHIT~! NNhaa, haaa, haaa~! Y-Yuuji~!"

    "He says nothing. His only response is to thrust even harder inside her."

    "And then. He changes the angle of his thrusting."

    "[k] moans harder. . . Her tongue lolls out of her mouth."

    show yuu1 19-7

    k "Nhaa, haa, haaa, haa, haaa m-more~!" with vpunch


    ##Heartbeats.

    play audio "Heartbeat.mp3"

    k "H-Haa, I-I can't, my body's, nnngh~! ! ! ♡ ♡ ♡ "

    show yuu1 19-8

    k "Y-Yuuji, harder, harder!"

    play audio "Heartbeat.mp3"

    k "I-I want it ♡! I want more!"

    #More heartbeats.

    "Her voice cracks as she screams louder and louder."

    play audio "Heartbeat.mp3"

    k "Nhnaa, haa, haa, Y-Yuuji~!"

    show yuu1 19-9

    yu "Scream more, baby. No one else can fuck you like I do."

    show yuu1 19-8

    k "Haa, haaa, haaa, my-my fucking brain's, haaa, shit~!"

    show yuu1 19-10

    "I've never heard her like this."

    "I've never heard her beg like this."

    "Not with any of the other guys. And. . . Not with me."

    show yuu1 19-11

    k "Y-Yuuji, s-slow, n-no, I-I mean, FUCK~!"

    show yuu1 19-10

    "She shakes her head. Her voice struggles to escape her past her moaning and screaming."

    "Yuuji seems completley unbothered."

    "He's into it for sure, but he's doing his best to look composed compared to her losing her mind."

    yu "Nnh. . . You've been waiting for this haven't you?"

    yu "I bet you've always thought what it would be like."

    show yuu1 19-9

    yu "Even with your boyfriend, you couldn't help but imagine."

    yu "Right?"

    show yuu1 19-13

    k "Hhhaaa, haa, nnhh, t-that's not-!"

    show yuu1 19-10 with hpunch

    k "Nnnnh, nnngh, mmhaa, haa, haaaa, haaaa, I-I-"

    play audio "Heartbeat.mp3"

    show yuu1 19-14

    "She looks over at me despite herself."

    "I've. . . Holy fuck I've never seen that look on her face."

    "But then. . . A smirk, hidden under her moaning."

    #"I can't even. . . I can't even tell if she's faking anymore."
    show yuu1 19-15

    k "[m]'s- He's- Nnh, haa, haaa♡"

    show yuu1 19-14

    yu "Go on. Say it."

    show yuu1 19-15

    k "Nhaa, haa, haaa, I. . . I've been thinking about this~"

    k "For so fucking looonggh{nw}"
    
    show yuu1 19-13 with vpunch
    
    extend "~!"

    k "Ha, haa, haaa, s-sorry~♡"

    k "Yuuji's cock is. . . so much fucking better than I thought~"

    show yuu1 19-9

    "In response to that, Yuuji grins."

    "And then. . . He thrusts even harder."

    "{i}*Plap, plap, plap*{/i}"

    "[k] goes silent for a moment before she explodes with her ecstasy-filled screams." 

    show yuu1 19-11

    k "Nnnnha~!!! Y-Yuuji, Yuuji, wait, wait, FUCK, FUCK~!" with vpunch

    k " Nnnh~! ! ! ! ! ♡ ♡ ♡ ♡ ♡" with vpunch

    k "Haa, haaaa, fuuuck~~! T-This, nhaa, t-this is so fucking~ Nnngh~!" with vpunch

    #k "I-I-! M-Make me cum! I want to cum~! Yuuji~!"

    "I can't feel anything."

    show yuu1 19-13

    k "Nnhaa, more, more, more~!"

    "Yuuji doesn't say anything."

    "He only fucks her."

    "No."

    "He makes love to her. . ."

    show yuu1 19-12

    k "FUCK~! Y-Yuuji, Yuuji, Yuuji~!"

    k "Aah~ Aaahn, ahh, aahn, mmh, mmhaaa ♡ ♡ ♡" with vpunch

    k "F-Fuck! Fuck! ! ! There, right there!"

    k "Please please please, fuck, fuck this is so fucking good~! ♡ ♡ ♡" with vpunch

    show yuu1 19-11

    "She trembles. Violently."

    play audio "Heartbeat.mp3"

    k "Oh my fucking god oh my fucking god I fucking can't-!"

    k "So good, so good, so fucking good ♡ ♡ ♡ -! ! !"

    show yuu1 19-12

    k "I-I'm, nhaa, haaaa, Y-Yuuji~! I'm cumming~! "

    k "I can't take it anymore~! I'm cumming I'm cumming~! ! !" with vpunch

    k "I'm- Mmnh nghh, nnnnh~! ! ! !" with vpunch

    show yuu1 19-10

    k "♡ ♡ ♡ ♡ ♡ ♡ ♡ " with coom

    stop sound

    "It's a silent orgasm."

    "She shakes, her nails digging fiercely into his back."

    "Yuuji stays connected with her as she continues reeling from her explosive climax."

    "[k]'s arms shake as she rests them at her sides."

    k "Haa, haaa, haaaaa, mhaaa, {i}*gulp*{/i}, haaaaa. . ."

    "She doesn't say anything."

    "Her breaths are just. . . labored. Heavy."

    "Yuuji smirks at her."

    "And then, he pulls out."

    show yuu1 21-1 with dissolve
    play audio "Heartbeat.mp3"

    "Just the act of taking his cock out of her is enough to make her shiver again."

    "He. . . he didn't cum. He didn't cum."

    "Not even with her sounding like that and screaming his name."

    "[k] cums easy. She can make any man cum."

    "But he. . ."

    "I gulp."

    "Yuuji leans over and kisses her cheek."

    yu "Fuck, you're so sexy, [k]."

    "[k] takes a few more breaths, looking up at him with glassy eyes."

    show yuu1 21-2

    k "Yuuji~ Y-You didn't cum. Did I do something wrong?"

    "What the fuck is that kind of question, [k]. I can't tell. I can't even tell anymore."

    "Yuuji smirks."

    yu "Meh, I can last a while. But I'll tell you, I came damn close."

    if YuujiKissFirstSceneHappened:

        "He kisses her, fully once more."

        "[k] moans softly as he takes her breath away."

    else:

        "He takes her hand and kisses it."

        "[k] breathes heavier at his touch."

    yu "And only you can do that. Just like only I can make you cum as hard as you did."

    "He looks at me."

    stop music fadeout 3

    yu "So what're you gonna do?"

    yu "Mind giving us some space now? You got your show didn't you?"

    "Despite my cold body, I feel my heart scream in my ears."

    m "I'm not leaving."

    "My voice shakes, but I'm still confident."

    m "It's my turn. After you're gone."

    "Yuuji scoffs."

    yu "You really think you-"

    show yuu1 21-3

    k "Yuuji~"

    show yuu1 21-4

    "[k]'s voice interrupts us."

    "He glances back at her."

    "She seems mostly recovered now, but she really does look like a mess, covered in sweat."

    show yuu1 21-3

    k "I'm horny."

    k "I want my boyfy now. Like. Really fucking bad."

    k "So if you wanna stay and be like [m] you can watch~"

    show yuu1 21-4

    "Yuuji's eyes go wide."

    "And my heart? Practically explodes."

    "He flaps his mouth open before sighing."

    yu "Alright. But next time, I'll make you feel so good you wouldn't even be able to think about him."

    show yuu1 21-3

    k "Mhm~"

    k "Thanks though Yuuji~"

    show yuu1 21-4

    "She says nothing more."

    "It seems he got the message."

    "After getting himself dressed, he glances back at us one last time. . . Before leaving the room."

    "My body moves on its own."
    
    show yuu1 22-1 with dissolve

    play sound "bedshove.mp3"

    play music "melancholy.mp3"

    "I get onto the bed, where [k]'s barely getting her breathing together, and kiss her."

    k "Mmfh~ Mmmh, mm, nnh~"

    show yuu1 22-4

    k "Mmmh, nnha, haa, {i}*gasp*{/i}"

    k "[m]~ H-Hehe~ What's wrong?"

    show yuu1 22-5

    "I can't even think anymore."

    m "I-I. . . W-What was. . . [k]-"

    "She throws her arms around my neck and kisses me again. Her breath is insanely hot in my mouth."

    "Her tongue practically feels like it's forcing its way in my mouth."

    show yuu1 22-1

    k "Mmh, mmh, mmm, mmn, [m]. . ."

    m "[k]. . . "

    "We gasp each others' names."

    "We separate after minutes of our searing hot kiss."

    "My cock is throbbing at this point. My body moves on its own to get ready to fuck her."

    show yuu1 22-3 with dissolve

    "But before I can, she instantly has a condom in her hands."

    "I take it from her and immediately roll it down my cock."

    show yuu1 22-5 with dissolve

    #"My heart thunders inside me."

    #"She didn't even think about it with Yuuji before I told her."

    #"But with me she wants it on automatically?"

    # m "Haa, haaa, haaa. . ."

    # k "Nnh. . . haa, haaaa, [m]~"

    # m "W-What?"

    # k "Mmh, aren't you, haa, gonna do something~?"

    # "I move slowly and grab the condom from her."

    "She moves her hips from side to side almost desperately as I struggle to maintain my composure."

    "C'mon. . . Keep it together. . ."

    "The condom rolls on my cock."

    "It's smaller than Yuuji's."

    # "Don't think."

    # "Don't think about it."

    # "But no matter how many times I say it I can't help it."

    "It might. . . not be as good. . ."

    "So I. . . I. . ."

    "I gulp."

    m "[k]. . ."

    show yuu1 22-4

    k "Haa, haaa~ Y-Yes, [m]?"

    show yuu1 22-5

    m "You're mine."

    show yuu1 23-1 with dissolve

    play sound "pen.ogg"


    "With those words, I penetrate her." with vpunch

    k "Nnh~! ! ! !"

    show yuu1 23-3

    k "Nhaa, haa, haa, haaa-"

    m "Nh- S-Shit. . ."

    show yuu1 23-2

    "She's tight. Incredibly fucking tight."

    "Despite being pounded by Yuuji, she's still gripping onto me so powerfully."

    "[k]'s face is burning red, biting her lip."

    show yuu1 23-3

    k "H-Haa, haaa, haaa~"

    "The both of us breathe heavily as we just stay connected."

    "I'm almost possessed by arousal."

    "I feel like if I move I'm gonna have to move slowly."

    play sound "plap.ogg" loop

    show yuu1 23-2

    #k "Y-Yuuji's felt better~"

    # k "Mmhf~!"

    # m "Haa. . . haaa. . . haaaa. . ."

    # m "W-What did you just. . . say?"

    # k "I-I said, nhaa, haa~ Y-Yuuji's was better~"

    # k "Nnh-!"

    # "Fuck. Fuck. Fuck."

    # "I feel like I'm about to lose it all in every sense of the word."

    # "And yet. . . My cock. . ."

    # "And my body. . ."

    # "They think differently."

    # "My hips start moving on their own."

    "I strengthen myself as much as I can before I start moving."

    "Ever so slowly."

    show yuu1 23-3

    k "Nhaa, haa, haa, ohhh fuck, nh-nha, haa, mhhaa, [m]-!"

    show yuu1 23-2

    "It feels like my mind's gone blank."

    show yuu1 24-2 with dissolve

    "I grab onto her waist tightly just how Yuuji did."

    "She's so soft. Fuck she's so soft."

    "Her skin is scalding to the touch, but I don't care."

    show yuu1 24-4

    k "Nhaa, h-holy shit, ha, haa, haaa, [m]~!"

    "Her perfect tits bounce as I thrust harder and harder inside her."

    "She hangs her head to the side, and yet. . . her eyes are locked onto mine, a slight smirk on her face."

    m "I'll. . . I'll show you-!"

    # m "W-What? A-Am I not that good after all?"

    "I thrust harder. Just barely enough that I don't bust immediately."

    "Her face doesn't change in the slightest."

    show yuu1 24-2

    k "Aaah, aahn, aah, hhaa~ S-Show me what?"

    show yuu1 24-2

    k "T-That you can do betteRR~?!"

    show yuu1 24-3 with vpunch

    k "Fuck~!"

    # k "Nhaa, haa, haaa~ y-you are, don't worry~"

    # k "I-It's, mmh-! I-It's just that Yuuji's was, haa, haa, G-God it was {i}amazing{/i}~"

    show yuu1 24-4

    k "Nnh~! ! ! Haa, haa, haaaa, f-fuuuck~!"

    "I slam my hips against her even harder than before."

    # m "Y-You, you-!"

    # m "Do you really mean it!?"

    k "Haa, haa, mhaaa~ Nnngh, nh, nhh, mmha-!"

    # k "M-Maybe~? Haa, haaa, haaa~"

    show yuu1 24-2

    "She grins at me."

    "When she was with Yuuji, she couldn't control herself at all."

    "So why can she-?!"

    "No, no!"

    "I can do better!"

    "Her eyes flutter ever so slightly."

    show yuu1 24-4

    k "Nnhhh, God, fuck. . . [m]~"

    m "T-Tell me, [k]. Who's better?!"

    k "Haa, haaa, aaah, aah, aaha~"

    show yuu1 24-2

    k "Not saying~?"

    "Fuck. Fuck. Fuck her."

    k "Maybe you can, nnh, t-tell~?"

    m "Haa, haaa, y-you mean it's Yuuji?!"

    k "M-Maaaybe~?"

    # k "I-Isn't this what you wanted?"

    # k "You wanted me to fuck my ex didn't you?"

    # k "And you told me you wanted me to {i}enjoy{/i} it~"

    # k "S-So I did."

    # k "It's, nhaa, it's not my fault that, mmmh-! I-it felt better than you~"

    show yuu1 24-4

    "{i}She. . .{/i}"

    "My mind goes blank."

    "My body moves on its own now."

    "[k]'s perfect. So she needs. . ."

    k "[m]~!"

    show yuu1 24-5

    k "W-Wait, wait, wait, nnh, nhhh~! ! !" with vpunch

    "I can't."

    "I need to prove it to her."

    "That I. . ."

    "That I can. . ."

    k "Nnnnhnhh-! ! !  Haa, haaa, haaa, haa, f-fuck, fuck, fuck, [m]-!" with vpunch

    show yuu1 24-6 with dissolve

    k "H-Holy sh-, nhaa, haa, haa s-slow dooWWWN~!" with vpunch

    k "Oh my god, oh my god, harder, harder, just like that." with vpunch

    k "S-Shit! Oh FUCK-! Right there, right there." with vpunch

    k "[m], [m], [m]-!"

    show yuu1 24-7

    k "More more more, please, please, fuck me~! ! !" with vpunch

    k "Nhaa, haa, haaaaa, oh shit-!" with vpunch

    k "Y-Yes, yes, I'm gonna, ohmigod, I'm gonna-!" with vpunch

    k "I'm gonna fucking cum-!" with vpunch

    k "[m]! ! !" with vpunch

    show yuu1 24-8 with coom

    stop sound

    play audio "coom.ogg" 
    k "NNnnnnnnnnnnnnnh~~~~ ! ! ! ! !" 

    k "Haa, haa, haaaa, shiiit!"

    "Her pussy clenches onto me so tightly it feels like it's gonna fall off."

    "My body finally gives in."

    "My vision goes blank. My cock vibrates almost painfully hard as cum shoots inside the condom, covering my head all over."

    "[k], meanwhile. . ."

    "She's breathing hard. Like almost too hard."

    show yuu1 25-1 with dissolve

    "Her chest rises quickly. She covers her face with one of her arms."

    "What just-"

    show yuu1 25-2

    "Wait."

    "Are those. . . tears?"

    "[k]."

    show yuu1 25-3

    "They definitely are tears, but she's. . .smiling."

    show yuu1 25-2

    k "Nhaa, haa, haaa. . ."

    k "Haa, haaa, o-oh my fucking, haa. . . haaa. . ."

    k "That was. . . That was the most. . ."

    show yuu1 25-4

    "She gasps for air."

    show yuu1 25-2

    k "You're so fucking hot."

    k "Maybe I should've stayed with Yuuji if it meant I got to see this every day~"

    # k "S-So? H-How was it?"

    # "She smirks at me through her haziness."

    # k "Did I do good enough, [m]?"

    # k "Did you like that netorare-ness?"

    show yuu1 25-4

    "Her smile falters just a little."

    show yuu1 25-5

    k "[m]. . . Do you still. . . lo-"

    show yuu1 26-1 with dissolve

    "I hug her. Tight. Her body trembles freely now, and she hugs me flush against her."

    m "I love you. I love you so fucking much, [k]."

    show yuu1 26-2
    
    m "You drive me insane."

    m "You just. . . you just made me cum harder than I ever have in my entire life."

    show yuu1 26-3

    m "And only. . . only you can do that, [k]."

    m "Fuck, I love you."

    show yuu1 26-4

    "She hugs me even tighter, if that's possible."

    show yuu1 26-6

    k "I love you too."

    "Her voice is hoarse after all of the screaming and moaning. But it's so. . . soft."

    k "H-Haha, I-I guess I was. . . a little more. . . scared than I thought."

    "I release her and look into her gorgeous amber eyes."

    m "Y-You were?"

    show yuu1 26-7

    "She scoffs and rolls her eyes. And she pouts. How the fuck is she so cute."

    show yuu1 26-8

    k "Of course I was you fucking idiot."

    k "I know you're into this whole netorase thing, but asking me to fuck my hung as fuck ex in front of you is an extra kind of horny!"

    k "I-I mean. It. . . It felt good. Like. . . Yuuji knows what he's doing, and fuck I'd be a liar if I didn't say that was. . . really sexy."

    k "So I didn't know how you'd react."

    k "But the look on your face after he, nnh, pulled out?"

    k "Almost made cum on its own~"

    k "A-And the way you. . . took me back, nnh. . ."

    k "So fuckin' sexy."

    # k "You told me to pretend, and so I did."

    # k "Even though a good chunk of it was the honest truth~"

    show yuu1 26-11

    "She grins at me with that oh so familiar smile."

    show yuu1 26-8

    k "But it's still. . . It's still scary."

    k "I didn't know if I took it too far."

    k "But I was. . . I was willing to risk it if it meant making you happier."

    k "S-So. . . Did it?"

    show yuu1 26-11

    menu:
        "Of course it did.":
            m "Of course it did, [k]."

    m "As. . . fucked as this sounds. . . I've never been happier."

    m "Not just because you were sexy as fuck. . ."

    m "But also because you did it for me."

    show yuu1 26-5

    "I kiss her once more. A true, loving, passionate, and personal kiss that only we can do."

    m "Thank you, [k]. I love you."

    show yuu1 26-8

    k ". . . You're not just saying that?"

    m "I mean I'd go another round with you if I could, but you emptied me in a single blow."

    show yuu1 26-9

    "She stares at me blankly. Then she breaks out into a true, genuine laugh."

    "God her voice makes my heart flutter."

    show yuu1 26-10

    k "Hahahaha~ God you're, hahaha, you're such a doofus!"

    k "Haa. . . God that was, haa, so intense."

    show yuu1 26-11

    "She lifts a hand and cups my cheek this time."

    "The look in her eyes. . . Fuck me. She's so beautiful."

    "She grins."

    show yuu1 26-10

    k "You said that out loud."

    m ". . . I did?"

    k "No, but you might as well have with how you're looking at me."

    k "C'mon. Say it. Sing praises on your cute girlfriend."

    show yuu1 26-11

    m ". . . Fine. You're beautiful, [k]. I couldn't ask for more."

    show yuu1 26-8

    k ". . . Oh I wasn't actually expecting you to say that."

    "She blushes fiercely and tries to hide herself with her face."

    show yuu1 26-6

    k "But thank you."

    k "For everything, [m]."

    k "Your brain's fucked up, but if I get to hear you say that more often then. . . this may not be too bad."

    show yuu1 26-10

    k "Ahhh, when should I call Yuuji again~"

    m "N-Not right now, at least."

    m "Because I meant it. You're mine, [k]."

    show yuu1 26-12

    "With one final laugh, she smiles at me."

    show yuu1 26-11

    k "No duh~"

    k "Love you~"

    show yuu1 26-12

    "After that, the night ends, with the two of us sleeping in each others' arms."

    stop music fadeout 3

    $ renpy.end_replay()

    jump daycycle
    #jump somewhere else