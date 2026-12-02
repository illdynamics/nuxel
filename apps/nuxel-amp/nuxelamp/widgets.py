from gi.repository import Gtk
class Clock(Gtk.DrawingArea):
    segments={"0":"abcdef","1":"bc","2":"abdeg","3":"abcdg","4":"bcfg","5":"acdfg","6":"acdefg","7":"abc","8":"abcdefg","9":"abcdfg"}
    lines={"a":(3,2,17,2),"b":(19,4,19,17),"c":(19,21,19,34),"d":(3,36,17,36),"e":(1,21,1,34),"f":(1,4,1,17),"g":(3,19,17,19)}
    def __init__(self):
        super().__init__();self.value="00:00";self.set_content_width(126);self.set_content_height(43);self.set_draw_func(self.draw);self.set_tooltip_text(self.value)
    def set_text(self,value):
        if self.value==value:return
        self.value=value;self.set_tooltip_text("Playback position "+value);self.queue_draw()
    def draw(self,widget,cr,w,h):
        width=sum(10 if c==":" else 24 for c in self.value)
        scale=min(w/max(1,width),h/40)
        cr.translate(0,(h-40*scale)/2);cr.scale(scale,scale);cr.set_line_width(3)
        for c in self.value:
            if c==":":
                cr.set_source_rgb(0,.9,.98)
                for y in (13,26):cr.rectangle(3,y,3,3)
                cr.fill();cr.translate(10,0);continue
            for key,line in self.lines.items():
                cr.set_source_rgb(*( (0,.9,.98) if key in self.segments.get(c,"") else (.025,.11,.13) ))
                cr.move_to(*line[:2]);cr.line_to(*line[2:]);cr.stroke()
            cr.translate(24,0)
