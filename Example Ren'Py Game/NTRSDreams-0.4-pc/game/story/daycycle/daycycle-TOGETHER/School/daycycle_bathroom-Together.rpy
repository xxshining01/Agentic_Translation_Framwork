label bathroom_together:
    show bg bathroomext behind kanade with dissolve
    show kanade outfit ex at right

    if "BathroomExt" in FirstTimeSchoolVisit:

        hide screen KanadeButton

        show kazo at left with moveinleft
        
        "After a little walk, we find ourselves near the bathrooms. We also spot our school's janitor cleaning nearby."

        play audio "Heartbeat.mp3"

        "Hm? I swear I saw him look at [k]'s legs for a second. . ." #Heartbeat

        show kazo htalk

        "Janitor" "Ah, hello."

        show kazo smile

        $ ex = "happytalk"

        k "Yo, Mr. Kazo! What're 'ya doin'?"

        $ ex = "neutral"

        show kazo htalk

        "Mr. Kazo" "Cleaning, as you can see. Feel free to go in. I usually clean these up after school."

        show kazo

        "Really? Hm. . ."

        show kazo htalk

        "Mr. Kazo" "If you'll excuse me, I have other places to clean. Get home safely."

        hide kazo with moveoutleft

        $ ex = "happytalk"

        k "Thanks!"

        $ ex = "neutral"

        "What if. . . I asked [k] to fuck Mr. Kazo?"

        play audio "Heartbeat.mp3"

        $ ex = "pensive"

        "{i}*Gulp*{/i}"

        $ ex = "talk"

        k "Hmm? What's up?"

        $ ex = "pensive"

        m "O-Oh, uh. Nothing."

        "[k] eyes me suspiciously, but decides not to say anything."

        $ ex = "neutral"

        "I'll ask her whenever I'm ready. . ."

        $ FirstTimeSchoolVisit.remove("BathroomExt")
        

    #show screen TalkButtons
    show screen KanadeButton
    window hide dissolve 
    $ SchoolBthrm = True
    call screen LocationSwitch1
    $ renpy.pause(hard=True)


label bathroomint_together:
    show bg bathroomint behind kanade with dissolve
    show kanade outfit ex at right

    if "Bathrooms" in FirstTimeSchoolVisit:

        hide screen KanadeButton

        $ ex = "talk"
        
        k "Ehhh. . . Uh. . . What're we doin' in here?"

        $ ex = "pensive"

        m "I'm. . . not too sure." 
        
        $ ex = "talk"

        show kanade outfit ex at pop

        "I actually do have some ideas, but they're a bit much to tell her out of the blue."

        show kanade at center with shortmove

        "Suddenly, [k] gets in front of me and pokes my chest, her face blushing a bit."

        $ ex = "smugtalk"

        k "Don't get ahead of yourself, silly."

        $ ex = "smug"

        m "R-Right. Right. Next time, then."

        $ ex = "neutral"

        show kanade at right with shortmove

        "It'd be nice if she brought guys here some time. But I'll listen to her and wait."

        $ FirstTimeSchoolVisit.remove("Bathrooms")


    
    #show screen TalkButtons
    $ SchoolBthrmInt = True
    show screen KanadeButton

    call screen LocationSwitch1
    window hide dissolve

    $ renpy.pause(hard=True)

