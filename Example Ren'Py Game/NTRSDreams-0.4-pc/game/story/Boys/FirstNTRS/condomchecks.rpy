label tanakacheck:

    if tanakafirstrun:
        if inventory.has_item(condoms): 
            
            $ tanakafirstrun = False      
            
            show tanaka htalk at left with moveinleft
                
            tan "So? Are you ready?"
            $ ex = "grince"
            show tanaka

            label .tanaka_got_condoms_late:

            k "Mhm~!"

            $ ex = "grin"
            play audio "Heartbeat.mp3"
            ". . .Hearing my girlfriend sound so eager to have sex with someone else is. . . a lot."

            if FirstSexHappened == False:
                            
                "Especially since it's going to be our first time. . ."

            "Tanaka grins and looks all over [k]'s body."

            $ ex = "smug"

            "She notices immediately and smirks. She leans forward and gives him a little show, right here in the hallway."
            play audio "Heartbeat.mp3"
            "A couple of guys nearby notice and stare with wide eyes."

            "I nudge [k] to get her to hold back a little bit."

            $ ex = "happytalk"

            k "Aw, too much~?"

            $ ex = "grin"

            m "Y-Yeah. . ."

            "[k] giggles, fixes herself up, and grabs my hand."

            $ ex = "happytalk"

            k "So? What're we gonna do?"

            $ ex = "grin"

            show tanaka htalk

            tan "Right. Listen. I've got an idea."

            show tanaka

            m "Yeah?"

            "He comes closer to us to get out of earshot of the others."

            show tanaka htalk

            tan "I've got this place we can go to so we can have some real privacy."

            $ ex = "talk"

            k "Oh? Really?"

            $ ex = "happytalk"

            k "Where is it?"

            $ ex = "grin"

            show tanaka htalk

            tan "On the other end of the city. Place's been busy with construction, but it should be open now."

            show tanaka
            $ ex = "happytalk"
            k "Hmm, okay. What do you think, [m]?"

            $ ex = "grin"

            menu:
                "Let's do it":
                    m "Yeah, let's do it."
                "Not yet.":
                    m "Actually. . . Not yet today."

                    $ ex = "happytalk"

                    k "Hm. . . Okay~ Sorry Tanaka, we're not ready yet after all~ We'll see you next time okay?"
                    show tanaka talk

                    tan ". . .I guess."

                    hide tanaka with moveoutleft

                    jump Hallway
                
            $ ex = "happytalk"

            label .tanakasex:
                    
            k "Okay~"

            $ ex = "grin"

            "She sidles up to Tanaka and bumps her shoulder against his."

            play audio "Heartbeat.mp3"

            $ ex = "smugtalk"

            k "Come on and lead the way, Tanaka. I'm sure my boyfriend can't wait anymore~"

            $ ex = "smug"

            stop music fadeout(5)

            ". . .She's not wrong."

            "Tanaka simply nods and leads us out of the school. . ."

            jump TanakaFirstSex   
        
        else:

            $ tanakafirstrun = False 
            
            $ tanaka_got_condoms_late = True
                    
            show tanaka htalk at left
                
            tan "So? Are you ready?"
            $ ex = "grince"
            show tanaka

            $ ex = "neutral"

            k ". . ."

            $ ex = "sur-mo"

            k "Oh! Wait! Do we have condoms, [m]?"

            $ ex = "neutral"

            "Checking my wallet and bag, I realize we don't."

            "After seeing my expression, [k] nods."

            $ ex = "happytalk"

            k "Sorry, Tanaka. We're gonna need condoms first before we, uh, have sex."

            $ ex = "grin"

            show tanaka talk

            tan "Hm. . ."

            tan "Why can't we use my own?"
            show tanaka
            $ ex = "happytalk"

            k "Do you have a whole box of 'em on you?"

            show tanaka talk

            tan "Why the fuck would I have that?"

            show tanaka

            $ ex = "happytalkce"

            k "'Cus my boyfriend won't be able to hold back after we do it~ He's gonna be a beast and we probably won't stop even after he finishes three times."
            
            $ ex = "grince"

            show tanaka talk
            tan "Holy shit, for real?"

            show tanaka

            m ". . .Probably."

            show tanaka talk

            tan "Damn, dude. Fine. I can wait."

            show tanaka

            $ ex = "happytalk"

            k "Thanks for understanding~ Look forward to it."

            $ ex = "grin"
                
            hide tanaka with moveoutleft

            "{i}You need condoms to continue this story{/i}"


            jump Hallway
    
    else:

        if inventory.has_item(condoms):

            show tanaka htalk at left with moveinleft

            tan "So, you ready?"

            show tanaka 

            menu: 
                "Yeah":
                    m "Yeah, we are. . ."

                    show tanaka htalk

                    tan "Nice."

                    tan "Should we get going then?"

                    show tanaka

                    if tanaka_got_condoms_late == False:

                        jump .tanakasex
                    else:
                        jump .tanaka_got_condoms_late
                
                "Not yet":

                    m "N-Not yet actually. . ."

                    show tanaka talk

                    tan "Hm. Whatever, then."

                    hide tanaka with moveoutleft
                    
                    jump Hallway
        
        else:

            show tanaka talk at left with moveinleft

            tan "You got your condoms?"

            show tanaka

            m "Not yet. We'll get them soon."

            show tanaka talk

            tan "Hmm. Aight."

            show tanaka

            $ ex = "happytalkce"

            k "Sorry, Tanaka~ Just wait a bit more!"
            $ ex = "grin"
            hide tanaka with moveoutleft            

            jump Hallway
 
label harutocheck:

    if harutofirstrun:
        if inventory.has_item(condoms):
            
            $ harutofirstrun = False

            show haruto htalk at left with moveinleft
            har "Hey, guys!"
            show haruto
            $ ex = "happytalkce"

            k "Heyoo~!"

            $ ex = "grin"



            "Haruto leans in and whispers to the both of us."

            show haruto htalk

            har "Can we finally have sex today?"

            show haruto 
            $ ex = "smugtalk"

            k "Oh wow~ Bold today aren't we?"

            $ ex = "grin"

            label .haruto_got_condoms_late:

            k "Mhm~!"

            play audio "Heartbeat.mp3"
            
            if FirstSexHappened == False:
                ". . .Hearing my girlfriend sound so eager to have sex with someone else is. . . a lot."
                "Especially since it's going to be our first time. . ."

            "Haruto stood still for a moment. A sliver of drool leaked out of the corner of his mouth."

            $ ex = "smug"

            "[k] giggles and pushes her breasts together."

            play audio "Heartbeat.mp3"

            "A couple of guys nearby notice and stare with wide eyes."

            "I nudge [k] to get her to calm down a bit."

            "He hurriedly wipes his mouth and nods adamantly."

            "With one last smile, she fixes herself up and holds my hand."

            $ ex = "happytalk"

            k "Hey, Haruto, why don't we head somewhere else for today?"

            $ ex = "grin"
            show haruto htalk

            har "H-Huh?"

            show haruto 

            "[k] and I come closer so we huddle and whisper."
            $ ex = "happytalk"

            k "Ever been to the northwest part of town?"
            
            $ ex = "grin"
            show haruto htalk

            har "No... Why?"
            show haruto 
            $ ex = "smugtalk"

            k "Well~ There's a love hotel there. We can have some real fun in there~"

            $ ex = "smug"
            show haruto htalk

            har "No shot. Seriously?"

            show haruto 
            $ ex = "smugtalk"

            k "So? Should we go?"

            $ ex = "grin"

            menu:
                "Let's do it":
                    m "Sure. Let's do it."
                "Not yet.":
                    m "Not yet, actually."

                    $ ex = "happytalkce"

                    k "Aw, okay. We'll catch you later, then okay, Haruto~?"

                    $ ex = "grin"
                    show haruto talk

                    har "Uh, wha, o-oh, okay. See ya."

                    hide haruto with moveoutleft

                    jump Classroom
                
            $ ex = "happytalkce"

            k "Yay~! "

            $ ex = "grin"

            label .harutosex:

            "She taps Haruto's shoulder, goes behind him, and pushes his back."

            $ ex = "happytalk"

            k "Follow us, Haruto~ I'm sure neither of you can wait anymore, hehe."

            $ ex = "neutral"

            "...She's not wrong."

            "Haruto nods hurriedly and follows us out of the school."
            stop music fadeout(5)

            jump HarutoFirstSex
        
        else:
            $ harutofirstrun = False

            $ haruto_got_condoms_late = True

            show haruto htalk at left with moveinleft
            har "Hey, guys!"
            show haruto
            $ ex = "happytalkce"

            k "Heyoo~!"

            $ ex = "grin"

            "Haruto leans in and whispers to the both of us."

            show haruto htalk

            har "Can we finally have sex today?"

            show haruto 
            $ ex = "smugtalk"

            k "Oh wow~ Bold today aren't we?"

            $ ex = "neutral"

            k "Hmm...?"

            $ ex = "sur"

            k ". . ."

            $ ex = "sur-mo"

            k "Oh wait! Do we have condoms, [m]?"

            $ ex = "sur"

            "Checking my wallet and bag, I realize we don't."

            $ ex = "neutral"

            "After seeing my expression, [k] nods."

            $ ex = "happytalk"

            k "Sorry, Haruto. We're gonna need condoms first before we, uh, have sex."

            $ ex = "grin"
            show haruto talk

            har "O-Oh, okay."

            har "Hold on... What if I have some on me?"

            show haruto 
            $ ex = "talk"

            k "Do you have whole box of 'em on you?"
            $ ex = "neutral"
            show haruto talk

            har "? ? ? Why would I?"

            $ ex = "smugtalk"

            k "Because my boyfriend won't be able to hold back after we do it~ He's gonna be a beast and we probably won't stop even after he finishes three times."
            $ ex = "grin"
            show haruto talk
            har "Damn! For real?!"

            show haruto 

            m "...Probably."

            show haruto talk

            har "Whew. Yeah, uh, I don't. I'll wait 'till you have it."

            show haruto 
            $ ex = "happytalk"

            k "Thanks for understanding~ Look forward to it."

            $ ex = "neutral"

            "{i}You need condoms to continue this story{/i}"


            $ needcondoms = True

            hide haruto with moveoutleft

            jump Classroom
        
    else:
        if inventory.has_item(condoms):
            show haruto htalk at left with moveinleft

            har "So, uh. . ."

            har "Are we good to go?"

            show haruto

            menu:
                "Yeah":
                    m "Yeah, we're ready."

                    har "Nice!!"

                    if haruto_got_condoms_late:

                        har "S-So, can we do it?"
                        
                        jump .haruto_got_condoms_late
                    
                    else:

                        $ ex = "smug"

                        k "Hehe~"

                        jump .harutosex

                "Not yet":
                    
                    m "Sorry, Haruto, not yet."

                    show haruto htalk

                    har "Damn. Next time, then, 'kay?"

                    hide haruto with moveoutleft

                    jump Classroom
            
            
            m "Yeah, we do."

            show haruto htalk

            har "Nice!!"

            har "So. . ."

            jump .haruto_got_condoms_late
        
        else:
            show haruto htalk at left with moveinleft

            har "Did you get what you need?"

            show haruto 

            m "Not yet. We'll get them soon."

            show haruto htalk

            har "Aw... Okay."

            $ ex = "happytalkce"

            k "Sorry, Haruto~ Just wait a bit more!"

            $ ex = "neutral"

            hide haruto with moveoutleft

            jump Classroom

label tarocheck:
    if tarofirstrun:
        if inventory.has_item(condoms):
            
            $ tarofirstrun = False

            show taro htalk at left with moveinleft

            tar "H-Hey, guys!"
            show taro 
            $ ex = "happytalk"

            k "Yo, Taro!"
            $ ex = "grin"
            show taro htalk

            tar "U-Um..."

            show taro 

            "He awkwardly walks up to us and gets close so no one can hear."

            show taro htalk

            tar "Can we, um, have sex this time?"

            show taro 
            $ ex = "smugtalk"

            k "Ooh~ How bold of you."

            $ ex = "happytalk"

            k "I'm down~"

            $ ex = "grin"

            show taro htalk
            
            label .taro_got_condoms_late:

            tar "So, uh, can we?"

            show taro 

            k "Mhm~!"
            play audio "Heartbeat.mp3"
            

            if FirstSexHappened == False:
                ". . .Hearing my girlfriend sound so eager to have sex with someone else is. . . a lot."
                "Especially since it's going to be our first time. . ."

            "Taro nods, eyes bulging out of his head."

            $ ex = "smugtalk"

            k "Getting excited, Taro~?"

            $ ex = "smug"

            "She bends over to expose her chest to him."

            "But she does it so provocatively that others have noticed."

            play audio "Heartbeat.mp3"

            "A couple of guys nearby notice and stare with wide eyes."

            "I nudge [k] to get her to calm down a bit."

            "She giggles, fixes herself up, and holds my hand."

            show taro htalk

            tar "W-Where should we, uh, do it?"

            show taro 
            $ ex = "happytalk"

            k "Ooh, can I suggest a place?"

            k "Let's do it in our classroom♥"

            $ ex = "grin"
            show taro htalk

            tar "Bwuh, huh?! Really?"
            show taro 

            "That's... a pretty extreme suggestion."

            $ ex = "happytalk"

            k "Yeah. I think it'd be pretty hot if we did in a place we're always at."

            k "But you're never there, Taro. So it'll be like you get a chance no other guy gets♥"
            $ ex = "grin"

            show taro htalk

            tar "R-Really..."

            tar "T-That sounds good!"

            show taro 
            $ ex = "happytalk"

            k "What about you, [m]?"

            $ ex = "grin"

            menu:
                "I am.":
                    m "Let's do it."

                "Let's hold off.":
                    m "Let's hold on it for a second, actually."

                    $ ex = "talk"

                    k "Oh? Okay."

                    $ ex = "happytalk"

                    k "We'll get back to you on that, Taro, 'kay?"

                    $ ex = "grin"

                    show taro htalk

                    tar "O-Okay."

                    hide taro with moveoutleft

                    jump Hallway

            label .tarosex:

            "I nod."

            stop music fadeout(5)

            $ ex = "happytalk"

            k "Yay~ Okay, let's wait until everyone's gone, then let's have some fun♥"

            $ ex = "grin"

            jump TaroFirstSex

        else:

            $ tarofirstrun = False

            $ taro_got_condoms_late = True

            show taro htalk at left with moveinleft

            tar "H-Hey, guys!"
            show taro 
            $ ex = "happytalk"

            k "Yo, Taro!"
            $ ex = "grin"
            show taro htalk

            tar "U-Um..."

            show taro 

            "He awkwardly walks up to us and gets close so no one can hear."

            show taro htalk

            tar "Can we, um, have sex this time?"

            show taro 
            $ ex = "smugtalk"

            k "Ooh~ How bold of you."

            $ ex = "happytalk"

            k "I'm down~"

            $ ex = "grin"

            $ ex = "neutral"

            k "Hmm...?"

            $ ex = "pensive"

            k ". . ."

            $ ex = "sur-mo"

            k "Oh wait! Do we have condoms, [m]?"

            $ ex = "neutral"

            "Checking my wallet and bag, I realize we don't."

            "After seeing my expression, [k] nods."
            
            $ ex = "happytalk"

            k "Sorry Taro! We need those before we do anything."

            $ ex = "grin"
            show taro htalk

            tar "O-Okay! Got it."

            tar "But... What if I have my own?"

            show taro 
            $ ex = "happytalk"

            k "Do you have whole box of 'em on you?"

            $ ex = "grin"
            show taro htalk

            tar "Uhh... No? Why?"

            show taro 
            $ ex = "smugtalk"

            k "Because my boyfriend won't be able to hold back after we do it~ He's gonna be a beast and we probably won't stop even after he finishes three times."

            $ ex = "smug"
            show taro htalk
            tar "Whoa... Seriously?"

            show taro 

            m "...Probably."

            show taro htalk

            tar "{i}*gulp*{/i}"

            tar "Okay, I'll wait."

            show taro 
            $ ex = "happytalk"

            k "Thanks for understanding~ Look forward to it."

            "{i}You need condoms to continue this story{/i}"

            hide taro with moveoutleft

            jump Hallway
    
    else:
        if inventory.has_item(condoms):
            show taro at left with moveinleft

            $ ex = "happytalk"

            k "Are we all ready, [m]~?"

            $ ex = "grin"

            menu:
                "Yes":
                    if taro_got_condoms_late == False:
                        jump .tarosex
                    else:
                        "I nod and look at Taro."

                        jump .taro_got_condoms_late
                    
                    stop music fadeout(5)
                "Not yet":
                    m "Let's hold off for a bit. . ."

                    $ ex = "happytalk"

                    k "Okay~"
                    $ ex = "grin"
                    show taro htalk

                    tar "R-Right. Sure."

                    hide taro with moveoutleft
                    jump Hallway
            
        else:
            show taro htalk at left with moveinleft

            tar "Did you happen to get what you needed?"

            show taro 

            m "Not yet. We'll get them soon."

            show taro htalk

            tar "Okay."

            show taro 
            $ ex = "happytalkce"

            k "Sorry, Taro~ Just wait a bit more!"

            $ ex = "grin"

            hide taro with moveoutleft

            jump Hallway
  