label HotDog:
    m "Why don't we get some food? I'm a little hungry."

    $ ex = "happytalk"

    k "Oh! Yeah, good idea. I haven't eaten all day."

    $ ex = "grin"

    "So the two of us went off to look for some food stalls."

    "And one man suddenly called out to us."

    "Hotdog Stand Man" "Yo, boyfriend! You wanna buy your girl some special Superland Park hot dogs?"

    $ ex = "happytalk"

    show kanade outfit ex at pop

    k "Food!!"

    k "Hm? But hey, what makes them special?"

    $ ex = "neutral"

    "The man grins and winks at us. I swear I could see a glint when he smiled. . ."

    "Hotdog Stand Man" "That's on you to find out!"

    $ ex = "pensive"

    m ". . .Sounds like a scam."

    $ ex = "talk"

    k "You don't have to, [m]. We can just wait 'till we get home."

    $ ex = "pensive"

    menu: 
        "We're here to have fun, so let's try it.":

            m "Look, we're here to have fun, right? So we might as well try."

            $ ex = "talk"

            k "Hmmmm. . ."

            $ ex = "happytalk"
            
            extend "if you say so. Okay, then. Two please!"

            $ ex = "neutral"

            "Hotdog Stand Man" "Attaboy!"

            m ". . .How much is it?"

            $ ex = "sur"

            "Hotdog Stand Man" "15$ per dog!"

            m "Hk. . . Typical amusement park price hikes. . .!"

            m "Bah, it's fine! Today's special."

            $ ex = "pensive"

            jump preshop3
            jump hotdogbuy

            label preshop3:
                $ parkdogscost = parkdogs.cost

            label hotdogbuy:
            menu:
                "Buy two hot dogs":
                    if inventory.buy(parkdogs):
                        jump continue3

            label continue3:
            $ current_money = inventory.money

            "I have $%(current_money)d left."

            "Hotdog Stand Man" "Aaaalrighty, there 'ya are! Enjoy it!"

            m "T-Thanks. . ."

            play audio "Footstep_Out.mp3"

            $ ex = "awkward"

            "We stare awkwardly at our food as we walk over to a nearby table."

            "The hot dogs he gave us are covered in sauces and veggie {p}And it's practically pouring out of the bun. . .!"

            "It. . . doesn't really look appetizing."

            $ ex = "talk"

            k "The heck is in this thing?"

            $ ex = "oh"

            m "What even makes it 15$?"

            $ ex = "sadbigsigh"

            k "Bleh I don't wanna know."

            $ ex = "pensive"

            "The condiments eventually start pouring over. . ."

            m "H-Hey, we gotta eat these quick, then!"

            $ ex = "talk"

            k "R-Right!"

            $ ex = "neutral"

            $ renpy.pause(1)

            $ ex = "smug"

            "I bring the hot dog close to my mouth when-"

            $ ex = "happytalkce"

            play audio "splat.mp3"

            k "Boom~!" with vpunch

            $ ex = "grin"

            "[k] shoves her food in my face."

            m "H-Hey!?"

            "Fuck, this shit is gross. It's all sticky and hot and it smells nasty. . ."

            "[k] stifles her laughter before she couldn't contain it anymore."

            $ ex = "happytalkce"
            show kanade at poppop

            k "Ahahaha~! T-The ketchup, oh my gosh, hahaha~!"

            $ ex = "grin"

            "The lukewarm ketchup and mayo drip down my face."

            $ ex = "happytalkce"

            show kanade at poppop

            "Luckily she didn't push too hard so that I can still eat my 15$ hot dog."

            "But I scowl at her through the dripping sauce."

            $ ex = "grin"

            m "Dammit, [k]!"

            "I put the hot dog down on the stand and turn to her."

            $ ex = "sur-mo"

            play music goofy fadein (0.5)

            k "O-Oh shit!"

            $ ex = "grince"

            show kanade at right, poppop with shortmove 

            "She spins and runs away. {p}I give chase immediately."

            show kanade at left, poppop with shortmove

            "All of the condiments on her hot dog start flying off as she runs."

            show kanade at center, poppop with shortmove

            $ ex = "happytalk"

            k "H-Hey! Careful! Don't touch the dress! It's all white!!"

            $ ex = "grin"

            m "Look at my damn face, [k]!!"

            $ ex = "happytalkce"

            k "Pfft~ A-Ahahaha~!! You look so dumb!"

            $ ex = "grin"
            show kanade at left, poppop with shortmove

            "She keeps giggling while she tries to run away."
            $ ex = "grince"

            show kanade at right, poppop with shortmove

            "But she's wearing nice, date clothes. She can't move too well."

            "I'm wearing proper sneakers."

            "So I immediately catch up to her."

            show kanade at center with shortmove

            "I grin as I grab [k]'s shoulder."

            $ ex = "sur-mo"

            k "Oops."

            "I spin her around and pay her back--A hot dog straight to the face."
            play audio "splat.mp3"
            hide kanade with dissolve

            "She pauses for a bit."

            "Then takes it off."
            
            $ ex = "ketchup sur"

            show kanade outfit ex at center with dissolve

            m "Pfft-!"

            "Holy shit. No wonder why she was laughing."

            "It's all in her hair and spread across her face in a huge mess."

            m "Hahahaha~!"

            $ ex = "ketchup htalk ce"

            k "Bleh. Gross."

            m "Aw man, you look totally hilarious."

            $ ex = "ketchup htalk"

            k "Dummy!"

            $ ex = "ketchup htalk ce"

            k "Hahahaha~!"

            $ ex = "ketchup htalk"

            k "Jeez, you're so dumb!"

            m "Says you! Why'd you even do that?!"

            $ ex = "ketchup htalk ce"

            k "Why not? It's fun~!"

            m "Yeah, but now we look like complete idiots."

            $ ex = "ketchup htalk"

            k "It's fine~ Remember? It's just us two today!"

            $ ex = "ketchup htalk ce"

            m ". . .Fine. Okay. "
            stop music fadeout(5)
            m "Let's at least eat the damn things so we don't waste our money."

            $ ex = "ketchup htalk"

            

            k "Okay~"

            scene bg amusement
            $ ex = "neutral"
            show kanade outfit ex at center
            with fade

            play music vibe1 
            

            "We finally sat down and ate our food."

            m "Honestly it's not even that bad."

            $ ex = "talk"

            k "Yeah, even after all that running it's still piping hot."

            $ ex = "happytalk"

            k "And everything on top is actually good!"

            $ ex = "neutral"

            m "Right."

            m ". . .Still not worth 15$."

            $ ex = "happytalk"

            k "Hehe, true."

            $ ex = "happytalkce"

            k "Thanks for buying them, though, [m]~ "

            m "You're welcome."

            $ ex = "neutral"

            "Despite the fun we had, we still got some weird stares."

            hide kanade with dissolve

            play audio "Footstep_Out.mp3"

            "So we went to the bathroom to clean ourselves up."

            "[k]'s taking a bit longer 'cause she had to reapply her makeup."

            $ ex = "sideeye"

            show kanade outfit ex at center with moveinright

            "After she walks out, she has a bit of a worrisome expression."

            $ ex = "talk"

            k "Uh, sorry if that was a bit much."

            $ ex = "pensive"

            m ". . .Hehe, it's fine. "

            m "You being dumb like that is why I love you."

            $ ex = "neutral"

            "She gives me a little nudge and smiles."
            $ ex = "happytalk"

            k "Okay. What else should we do?"

            $ ex = "grin"

            jump destination

label MascotPic:
    m "Why don't we walk around for a little bit? Just to see what the rest of the park's like?"

    $ ex = "happytalkce"

    k  "Sure! Sounds good!" 

    $ ex = "neutral"

    "The two of us decided to start walking around the park, taking in all of the sights."

    "When all of a sudden. . ."

    $ ex = "sur-talk"
    show kanade at pop
    
    k "Oh my gosh is that Kumara?!"

    $ ex = "happytalk"

    show kanade at poppop

    "Her scream made me jump. {p}When I turn around, I see that [k]'s jumping up and down, pointing at a pink bear taking a picture with someone."

    "Ahh, right. If I recall, she's a big fan of her. I don't really get it, but it's nice to see her so excited."

    $ ex = "grin"

    m "Looks like it. Must be a collab with Anrio or something."

    "Hmm, looks like there's a line to have a photo op."

    m "Wanna take a picture with her?"

    $ ex = "sur"

    "[k] stares and blinks at me for a few seconds before she snaps out of it."

    $ ex = "sur-talk"

    k "H-Huh, for real?!"

    $ ex = "sur"

    m "Yeah."

    $ ex = "happytalkce"

    k "O-Okay! Yeah! Let's do it! !"

    $ ex = "talk"

    k "Oh, wait, it says we can only take official pictures with her."

    $ ex = "sadbigsigh"

    k "S-Shoot, it also costs 30$ for one picture. . .!"

    $ ex = "poutmo"

    k "And I don't wanna make you wait long just so I can take a pic. . ."

    $ ex = "pensive"

    m ". . ."

    menu:
        "It's fine, [k].":
    
            m "It's fine, [k]. We can spend a lot today."

            $ ex = "talk"

            k "A-Are you really sure?"

            $ ex = "pensive"

            m "Yeah. If you want a picture, I can wait for you."

            k ". . ."

            $ ex = "happytalkce"

            extend "Thanks, [m]!!"

            $ ex = "neutral"

            "As long as she's happy, I don't mind anything."

            scene bg amusement
            show kanade outfit ex at right
            with fade

            ##fade

            "30 minutes later"

            "Kumara" "Awight~! Who's next!"

            show kanade at pop
            $ ex = "talk"

            k "M-Me! O-Okay, let's do this!"

            $ ex = "grin"

            show kanade at center with shortmove

            "Kumara" "30$ pwease."

            "Sheesh, asking for payment right off the bat?"

            "Parks are cruel. . .!"
            
            jump preshop2
            jump kumarapic

            label preshop2:
                $ parkpiccost = parkpic.cost

            label kumarapic:
            menu:
                "Pay for the picture":
                    if inventory.buy(parkpic):
                        jump continue2

            label continue2:
            $ current_money = inventory.money

            "Paid 30$."

            "I have $%(current_money)d left. . ."

            m "Make sure it's a good one, [k]."

            $ ex = "talk"

            k "Y-Yeah!"

            $ ex = "happytalk"

            k "H-Hi Kumara!"

            "Kumara" "Hewwo! Weady for a picture?"
            
            $ ex = "happytalkce"

            k "Y-Yeah!"

        ##Image change

            hide kanade
            show mascot
            with dissolve

            "[k] awkwardly shimmies closer to the mascot."

            "Her face is completely flushed."

            "Kumara" "Say cheese~!"

            "In a panic, [k] poses quickly."

            k "Yay~!"

            ". . ."

            "Damn, she's cute."

            "Kumara" "Awight, next~!"

            hide mascot
            show kanade outfit ex at center
            with dissolve

            "[k]'s immediately booted away from the mascot and she walks towards me."

            $ ex = "grin"

            m "That wasn't 'cheese', [k]."

            $ ex = "happytalk"

            k "Shh! I got nervous!"

            $ ex = "happytalkce"

            k "Haaa, Kumara's so cute~!"

            $ ex = "grince"

            m "You're even cuter."

            $ ex = "neutral"

            $ renpy.pause(1)

            $ ex = "kiss"

            "[k] kisses me on the cheek."

            $ ex = "smugtalk"

            k "Flattery won't get you anywhere~"

            $ ex = "grin"

            "After a bit of a wait, an attendant gave us the photo."

            $ ex = "happytalk"

            k "Aww, this is really nice! You should've been in it, too, [m]."

            $ ex = "neutral"

            m "It's not really my thing. I'm just glad you like it."

            $ ex = "talk"

            k "Oh, it's got a link on the back for a digital copy."

            $ ex = "happytalk"

            k "Then, here!"

            "She hands me the photo." with vpunch

            $ ex = "neutral"

            m "Hey, you sure you wanna give it to me? It's a keepsake for you."

            $ ex = "happytalk"

            k "You paid for it. And since you didn't wanna be in it, I might as well share it with you."

            $ ex = "happytalkce"

            k "So take it, [m]! I won't budge on this."

            $ ex = "neutral"

            "She smiles at me."

            m "Might as well. It {i}is{/i} a cute photo."

            $ ex = "happytalkce"

            k "Riiight? "

            $ ex = "happytalk"

            k "Okay, what's next?"

            $ ex = "grin"

    jump destination

label HorrorAtr:
    m "How about the haunted house?"

    $ ex = "talk"

    k "T-The haunted house, huh?"

    $ ex = "oh"

    m "Yep. Remember we saw it's the park's specialty?"

    $ ex = "talk"

    k "Yeah, but I. . ."

    $ ex = "sadbigsigh"

    k "Oh, c'mon, you know I'm not good with scary shit!"

    $ ex = "pout"

    m "I know. If you don't want to, we don't have to."

    $ ex = "poutmo"

    k "B-But it'd be a waste if we don't at least try, wouldn't it?"

    $ ex = "talk"

    k "And we're already here, so. . ."

    $ ex = "poutce"

    k ". . ."

    menu: 
        "Let's do it":
            m "Why don't we try it out?"

            $ ex = "pout"

            "I take her hand and hold it tight."

            m "You shouldn't be scared if I'm here, right?"

            $ ex = "angrytalk"

            k "Yes I will, stupid!"

            $ ex = "angrytalksmall"

            k "If it's scary, it's scary. "

            $ ex = "angrytalk"

            k "Ahhh, dammit! Fine. Let's go!"

            $ ex = "confidenttalk"

            k "I can take it!"

            k "And you better not try anything in there, okay?!"

            $ ex = "neutral"

            m "Haha, okay, okay, I promise."

            scene black
            show haunted talk at right
            with fade

            k "Hooly shit. . ."

            k "H-Hey, something just moved there, right?!"

            show haunted neutral

            m "Y-Yeah, I think so."

            show haunted closed

            "[k] grabs me tightly. Small tears appear in her eyes."

            "H-Honestly this place is pretty intense."

            show haunted neutral

            "They've got ambient noises and everything is just really immersive."

            "We're almost at the end. [k]'s held out really well."

            show haunted talk

            k "[m] this place is messed up, I swear."

            k "Sadistic freaks!"

            play audio "slam.mp3"

            "{i}*BANG*{/i}" with vpunch

            show haunted panic

            k "Shit!!!!"

            "[k] grabs me tighter and runs as fast as she can."

            scene bg amusement
            $ ex = "sadbigsigh"
            show kanade outfit ex at center
            with fade

            k "That was way too much, dammit!"

            $ ex = "poutce"

            m "I-I know, holy crap."

            $ ex = "sadbigsigh"

            k "Bleh. That whole thing gave me the creeps."

            $ ex = "happytalk"

            k "At least you were there."

            $ ex = "neutral"

            m "Oh~ So I did make it less scary for you."

            $ ex = "angrytalk"

            k "Duh, stupid. " 
            
            $ ex = "happytalk"
            
            extend "Agh, whatever."

            k "What're we doing next?"

            $ ex = "grin"

            jump destination
