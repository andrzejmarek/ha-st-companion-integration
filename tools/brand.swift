// Regenerate from the project root using swift tools/brand.swift (macOS).
import AppKit

func rgb(_ n:Int) -> NSColor {
    NSColor(srgbRed:CGFloat(n >> 16)/255, green:CGFloat((n >> 8) & 255)/255, blue:CGFloat(n & 255)/255, alpha:1)
}
// Coordinates on a 128-point grid, origin at lower left.
// The short links stop inside each ring so all five centres stay transparent.
func mark(_ dark:Bool) {
    let roof=rgb(dark ? 0x4877FF : 0x0439EF)
    let wall=rgb(0x00A6F5)
    let apex=NSPoint(x:64,y:113)
    let left=NSPoint(x:17,y:72), right=NSPoint(x:111,y:72)
    let baseL=NSPoint(x:17,y:15), baseR=NSPoint(x:111,y:15)
    func link(_ a:NSPoint,_ b:NSPoint,_ color:NSColor) {
        let d=hypot(b.x-a.x,b.y-a.y)
        let dx=10*(b.x-a.x)/d, dy=10*(b.y-a.y)/d
        let p=NSBezierPath()
        p.move(to:NSPoint(x:a.x+dx,y:a.y+dy))
        p.line(to:NSPoint(x:b.x-dx,y:b.y-dy))
        color.setStroke()
        p.lineWidth=10.4
        p.stroke()
    }
    func ring(_ pt:NSPoint,_ color:NSColor) {
        let p=NSBezierPath(ovalIn:NSRect(x:pt.x-10.8,y:pt.y-10.8,width:21.6,height:21.6))
        p.lineWidth=7.2
        color.setStroke()
        p.stroke()
    }
    link(apex,left,roof)
    link(apex,right,roof)
    link(left,baseL,wall)
    link(right,baseR,wall)
    link(baseL,baseR,wall)
    ring(apex,roof)
    for pt in [left,right,baseL,baseR] { ring(pt,wall) }
}
func render(_ name:String,_ height:Int,logo:Bool=false,dark:Bool=false,universal:Bool=false) throws {
    let width=logo ? height*7/2 : height
    let image=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:width,pixelsHigh:height,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
    NSGraphicsContext.saveGraphicsState()
    let ctx=NSGraphicsContext(bitmapImageRep:image)!
    NSGraphicsContext.current=ctx
    ctx.cgContext.scaleBy(x:CGFloat(height)/128,y:CGFloat(height)/128)
    mark(dark)
    if logo {
        let text="ST Companion" as NSString
        let color=rgb(universal ? 0x277ADD : (dark ? 0xFFFFFF : 0x202124))
        let font=NSFont.systemFont(ofSize:46,weight:.semibold)
        let attrs:[NSAttributedString.Key:Any]=[.font:font,.kern:-0.8,.foregroundColor:color]
        let size=text.size(withAttributes:attrs)
        text.draw(at:NSPoint(x:146,y:(128-size.height)/2+1),withAttributes:attrs)
    }
    ctx.flushGraphics()
    NSGraphicsContext.restoreGraphicsState()
    try image.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:name))
}
let brand="custom_components/st_companion/brand/"
for n in 1...2 {
    let suffix = n==2 ? "@2x.png" : ".png"
    for dark in [false,true] {
        let prefix=brand+(dark ? "dark_" : "")
        try render(prefix+"icon"+suffix,256*n,dark:dark)
        try render(prefix+"logo"+suffix,192*n,logo:true,dark:dark)
    }
}
