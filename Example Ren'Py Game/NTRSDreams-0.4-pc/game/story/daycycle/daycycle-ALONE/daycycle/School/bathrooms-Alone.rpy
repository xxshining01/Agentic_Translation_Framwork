label bathroom_alone:

    scene bg bathroomext with dissolve
    $ SchoolBthrm = True

    if Kazo == 0:
        jump Kazo_Alone_1
    else:
        pass
    hide screen daboyz
    call screen LocationSwitch1

