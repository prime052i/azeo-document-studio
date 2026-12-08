#import <AppKit/AppKit.h>
#import <PDFKit/PDFKit.h>

// Each view page is already imposed onto an entire sheet. AppKit's default
// PDFKit print operation additionally offsets it by the printer's imageable area.
@interface AzeoSheetView : NSView
@property(nonatomic, strong) PDFDocument *document;
@end

@implementation AzeoSheetView
- (BOOL)knowsPageRange:(NSRangePointer)range {
    *range = NSMakeRange(1, self.document.pageCount);
    return YES;
}
- (NSRect)rectForPage:(NSInteger)page {
    return self.bounds;
}
- (NSPoint)locationOfPrintRect:(NSRect)rect {
    return NSZeroPoint;
}
- (void)drawRect:(NSRect)rect {
    NSInteger number = NSPrintOperation.currentOperation.currentPage;
    if (number < 1 || number > (NSInteger)self.document.pageCount) return;
    PDFPage *page = [self.document pageAtIndex:(NSUInteger)(number - 1)];
    [page drawWithBox:kPDFDisplayBoxMediaBox toContext:NSGraphicsContext.currentContext.CGContext];
}
@end

// The Rust host supplies only a newly composed, passive print PDF.
static NSPrintOperation *AzeoPrintOperation(NSData *sheets) {
    PDFDocument *document = [[PDFDocument alloc] initWithData:sheets];
    PDFPage *first = [document pageAtIndex:0];
    if (!first) return nil;
    NSPrintInfo *info = [NSPrintInfo.sharedPrintInfo copy];
    NSSize size = [first boundsForBox:kPDFDisplayBoxMediaBox].size;
    info.paperSize = NSMakeSize(MIN(size.width, size.height), MAX(size.width, size.height));
    info.orientation = size.width > size.height ? NSPaperOrientationLandscape : NSPaperOrientationPortrait;
    info.leftMargin = info.rightMargin = info.topMargin = info.bottomMargin = 0;
    info.horizontalPagination = info.verticalPagination = NSPrintingPaginationModeClip;
    info.horizontallyCentered = info.verticallyCentered = NO;
    AzeoSheetView *view = [[AzeoSheetView alloc] initWithFrame:NSMakeRect(0, 0, size.width, size.height)];
    view.document = document;
    NSPrintOperation *operation = [NSPrintOperation printOperationWithView:view printInfo:info];
    operation.jobTitle = @"Azeo print sheets";
    return operation;
}

int azeo_print_sheets(const unsigned char *bytes, size_t length) {
    @autoreleasepool {
        NSPrintOperation *operation = AzeoPrintOperation([NSData dataWithBytes:bytes length:length]);
        if (!operation) return -1;
        return [operation runOperation] ? 1 : 0;
    }
}
