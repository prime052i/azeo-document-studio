#import <AppKit/AppKit.h>
@interface QualificationView : NSView
@end
@implementation QualificationView
- (void)drawRect:(NSRect)rect {
    [@"Azeo AppKit print qualification" drawAtPoint:NSMakePoint(12,100)
        withAttributes:@{NSFontAttributeName:[NSFont systemFontOfSize:16]}];
}
@end
int main(int argc, const char **argv) {
    @autoreleasepool {
        if(argc!=3)return 2;
        [NSApplication sharedApplication];
        NSPrinter *printer=[NSPrinter printerWithName:@(argv[1])];
        if(!printer)return 3;
        NSPrintInfo *settings=[[NSPrintInfo sharedPrintInfo] copy];
        settings.printer=printer; settings.jobDisposition=NSPrintSpoolJob;
        QualificationView *view=[[QualificationView alloc] initWithFrame:NSMakeRect(0,0,280,180)];
        NSPrintOperation *op=[NSPrintOperation printOperationWithView:view printInfo:settings];
        op.jobTitle=@(argv[2]); op.showsPrintPanel=NO; op.showsProgressPanel=NO;
        return [op runOperation]?0:4;
    }
}
