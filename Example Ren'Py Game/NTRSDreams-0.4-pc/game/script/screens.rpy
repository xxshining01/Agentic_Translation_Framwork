screen arrow():
    imagebutton:
        ypos 23
        auto "arrow_%s.png" action [Hide("arrow"), Show("LocationSwitch1")]


screen left_choice_menu():
    window:
        background None
        xalign 0.0
        yalign 0.5

    vbox: 
        spacing 10
        xalign 0.0
        for i, choice in enumerate(_choices):
            button:
                text choice.caption
                action choice.action
                background "#00000080"
                hover_background "#ffffff30"
                padding (10, 5)

#screen Inventory(modal, True):
    #imagebutton: 
        #xpos 45
        #ypos 900
        #auto "book_%s.png" action [ui.callsinnewcontext("inventory")]

screen LocationSwitch1():
    add "changelocation_hover" xpos 67 ypos 34
    imagebutton: 
        xpos 45
        ypos 900
        auto "book_%s.png" action [ui.callsinnewcontext("inventory")]
    
    if time_day:
        use SchoolLocations
    elif time_afternoon:
        use CityLocations
    elif time_evening:
        use HomeLocations

screen SchoolLocations():

    if SchoolHallway:
        imagebutton:
            xpos 0
            ypos 23
            auto "arrowreturn_%s.png" action [Hide("LocationSwitch1"), Show("arrow")]
        imagebutton:
            xpos 83
            ypos 163
            auto "bathrooms_%s.png" action SetVariable("SchoolHallway", False), [ToggleScreen("LocationSwitch1")], Jump("Bathrooms")
        imagebutton:
            xpos 83
            ypos 279
            auto "classroom_%s.png" action SetVariable("SchoolHallway", False), [ToggleScreen("LocationSwitch1")], Jump("Classroom")
        imagebutton:
            xpos 83
            ypos 395
            auto "rooftop_%s.png" action SetVariable("SchoolHallway", False), [ToggleScreen("LocationSwitch1")], Jump("Rooftop")
        imagebutton:
            xpos 83
            ypos 511
            auto "outside_%s.png" action SetVariable("SchoolHallway", False), [ToggleScreen("LocationSwitch1")], Jump("Outside")
    elif SchoolRoom:
        if [SchoolHallway] in FirstTimeSchoolVisit:
            add "exclamation point.png":
                xpos 83
                ypos 163
        imagebutton:
            xpos 0
            ypos 23
            auto "arrowreturn_%s.png" action [Hide("LocationSwitch1"), Show("arrow")]
        imagebutton:
            xpos 83
            ypos 163
            auto "hallway_%s.png" action SetVariable("SchoolRoom", False), [ToggleScreen("LocationSwitch1")], Jump("Hallway")
    elif SchoolBthrm:
        imagebutton:
            xpos 0
            ypos 23
            auto "arrowreturn_%s.png" action [Hide("LocationSwitch1"), Show("arrow")]
        
        imagebutton:
            xpos 83
            ypos 279
            auto "hallway_%s.png" action SetVariable("SchoolBthrm", False), [ToggleScreen("LocationSwitch1")], Jump("Hallway")
        imagebutton:
            xpos 83
            ypos 163
            auto "goinside_%s.png"action SetVariable("SchoolBthrm", False), [ToggleScreen("LocationSwitch1")], Jump("BathroomInt")
    elif SchoolBthrmInt:
        
        imagebutton:
            xpos 83
            ypos 163
            auto "bathrooms_%s.png" action SetVariable("SchoolBthrmInt", False), [ToggleScreen("LocationSwitch1")], Jump("Bathrooms")
    elif SchoolRooftop:

        imagebutton:
            xpos 83
            ypos 163
            auto "hallway_%s.png" action SetVariable("SchoolRooftop", False), [ToggleScreen("LocationSwitch1")], Jump("Hallway")
    elif SchoolExt:

        if overworld_together == False:    

            imagebutton:
                xpos 83
                ypos 163
                auto "hallway_%s.png" action SetVariable("SchoolExt", False), [ToggleScreen("LocationSwitch1")], Jump("Hallway")
            imagebutton:
                xpos 83
                ypos 279
                auto "leave_%s.png" action SetVariable("SchoolExt", False), [ToggleScreen("LocationSwitch1")], Jump("OutsideConfirmationAlone")
        else:
            imagebutton:
                xpos 83
                ypos 163
                auto "hallway_%s.png" action SetVariable("SchoolExt", False), [ToggleScreen("LocationSwitch1")], Jump("Hallway")
            imagebutton:
                xpos 83
                ypos 279
                auto "leave_%s.png" action SetVariable("SchoolExt", False), [ToggleScreen("LocationSwitch1")], Jump("OutsideConfirmation")
        



    
            


screen CityLocations():
    if CityMain:
        
        #ConvenienceStore
        imagebutton:
            xpos 83
            ypos 163
            auto "conveniencestore_%s.png" action SetVariable("CityMain", False), [ToggleScreen("LocationSwitch1")], Jump("Convenience")   
        #maidcafey 
        imagebutton:
            xpos 83
            ypos 279
            auto "maidcafe_%s.png" action SetVariable("CityMain", False), [ToggleScreen("LocationSwitch1")], Jump("Green")
        #alleyway
        imagebutton:
            xpos 83
            ypos 395
            auto "alley_%s.png" action SetVariable("CityMain", False), [ToggleScreen("LocationSwitch1")], Jump("Alley")
        #gohome
        imagebutton:
            xpos 83
            ypos 511
            auto "gohome_%s.png" action SetVariable("CityMain", False), [ToggleScreen("LocationSwitch1")], Jump("HomeEveningConfirmation")
        
    if CityConvenience:
        
        imagebutton:
            xpos 83
            ypos 163
            auto "street_%s.png" action SetVariable("CityConvenience", False), [ToggleScreen("LocationSwitch1")], Jump("Street")
        imagebutton:
            xpos 83
            ypos 279
            auto "maidcafe_%s.png" action SetVariable("CityConvenience", False), [ToggleScreen("LocationSwitch1")], Jump("Green")  
    if CityLoveHotel:
        
        imagebutton:
            xpos 83
            ypos 163
            auto "street_%s.png" action SetVariable("CityLoveHotel", False), [ToggleScreen("LocationSwitch1")], Jump("Street")
    ### \/ Now Maid Cafe
    if CityGreen:
        
        imagebutton:
            xpos 83
            ypos 163
            auto "street_%s.png" action SetVariable("CityGreen", False), [ToggleScreen("LocationSwitch1")], Jump("Street")
        imagebutton:
            xpos 83
            ypos 279
            auto "conveniencestore_%s.png" action SetVariable("CityGreen", False), [ToggleScreen("LocationSwitch1")], Jump("Convenience")  
    if CityAlley:
        
        imagebutton:
            xpos 83
            ypos 163
            auto "street_%s.png" action SetVariable("CityAlley", False), [ToggleScreen("LocationSwitch1")], Jump("Street")
        if risacity:
            imagebutton:
                xpos 83
                ypos 279
                auto "lovehotel_%s.png" action SetVariable("CityAlley", False), [ToggleScreen("LocationSwitch1")], Jump("LoveHotel")



screen HomeLocations():
    if HomeLiving:
        imagebutton:
            auto ""

screen tooltip():
    vbox:
        textbutton _("Taro"):
            tooltip _("Taro")
        
    

    


label TurnOffSchHallway:
    $ SchoolHallway = False

label TurnOffSchlBathrooms:
    $ SchoolBthrm = False
    

label TurnOffSchlExt:
    $ SchoolExt = False

label TurnOffSchlBathroomInt:
    $ SchoolBthrmInt = False

label TurnOffSchlRoom:
    $ SchoolRoom = False

#screen TalkButtons():
    #imagebutton:
        # xpos 1358
        # ypos 860
        # auto "kanadeicon_%s.png" action [ToggleScreen("TalkButtons")], [Hide("arrow")], Jump("KanadeTest")

screen centeredbox(said):
    style_prefix "centered"
    hbox:
        xalign 0.5
        yalign 0.5
        frame:
            background Frame("/gui/transparent.png")
            vbox:
                box_wrap True
                xalign 0.5
                yalign 0.5
                text __(said)
style centered_text:
    text_align 0.5
    layout "subtitle"





label KanadeTest:
    show kanade outfit ex 

    k "Hmm? What's up?" with fastdissolve

screen journal():
    imagebutton: 
        xpos 45
        ypos 900
        auto "book_%s.png" action [ui.callsinnewcontext("inventory")]

label usecondom:
    if inventory.has_item(condoms):
        $ inventory.use_item(condoms)
        $ condomcount += 9
        "I have [condomcount] condoms left."
    elif condomcount >= 1:
        $ condomcount -=1
        "I have [condomcount] condoms left."
    return

label inventory:
    "I have %(current_money)d dollars."
    if inventory.has_item(condoms):
        "I have [condomcount] box of condoms."
    else:
        "I have nothing else."
### Example of using a box and getting the remaining ones
        #if inventory.has_item(condoms):
            #menu:
                #"Use condom?"
                #"Yes":
                    #$ inventory.use_item(condoms)
                    #$ condomcount += 9
                #"No":
                    #jump Convenience
    #### NOTHING CAN GO BELOW inventory LABEL########################################

