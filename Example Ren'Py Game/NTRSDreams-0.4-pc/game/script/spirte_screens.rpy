screen KanadeButton():
    if time_day:
        imagebutton:
            idle "school_click.png"
            focus_mask True
            at right
            action Call("kanade_sprite_talk")
    else:
        imagebutton:
            idle "afternoon_click.png"
            focus_mask True
            at right
            action Call("kanade_sprite_talk")


screen HarutoButton():
    imagebutton:
        idle "haruto.png"
        focus_mask True
        at left
        action Call("HarutoConf")
    
screen TanakaButton():
    imagebutton:
        idle "tanaka.png"
        focus_mask True
        at left
        action Call("TanakaConf")

screen TaroButton():
    imagebutton:
        idle "Taro.png"
        focus_mask True
        at lef
        action Call("TaroConf")

screen daboyz():
    if SchoolRoom:
        ####HARUTO CONDITIONALS#####
        if Haruto >= 0:
            #imagebutton:
                #xpos 300
                #ypos 800
                #auto "harutoicon_%s.png" action SetVariable("SchoolRoom", False), [ToggleScreen("daboyz")], Jump("HarutoConf")
                #tooltip "Haruto"
            imagebutton:
                idle "harutosmol.png"
                focus_mask True
                at left
                action Call("HarutoConf")
                
    if SchoolHallway:
        ###TARO CONDITIONALS###
        if Taro >= 0:
            #imagebutton:
                #xpos 300
                #ypos 800
                #hovered SetVariable("screen_tooltip", "Taro")
                #unhovered SetVariable("screen_tooltip", "")
                #auto "taroicon_%s.png" action SetVariable("SchoolHallway", False), [ToggleScreen("daboyz")], Jump("TaroConf")
                #tooltip "Taro"
            imagebutton:
                idle "Taro.png"
                focus_mask True
                at taroleft
                action Call("TaroConf")
        #######TANAKA CONDITIONALS#############        
        if Tanaka >= 0:
            #imagebutton:
                #xpos 550
                #ypos 800
                #hovered SetVariable("screen_tooltip", "Taro")
                #unhovered SetVariable("screen_tooltip", "")
                #auto "tanakaicon_%s.png" action SetVariable("SchoolHallway", False), [ToggleScreen("daboyz")], Jump("TanakaConf")
                #tooltip "Tanaka"
            imagebutton:
                idle "tanaka.png"
                focus_mask True
                at tanakaleft
                action Call("TanakaConf")
        
        
    #$ tooltip = GetTooltip()

    #if tooltip:
        #timer 0.1 repeat True action Function(get_mouse)
        #$ mx = mouse_xy[0] - 30
        #$ my = mouse_xy[1] + 30
        #text tooltip:
            #pos(mx, my)
            #color "#fff"
            #size 15
            #outlines [(2, "#000005", 0, 0)]