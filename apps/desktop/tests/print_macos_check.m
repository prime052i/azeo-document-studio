// Compile as a standalone QA executable with AppKit and PDFKit. All output goes to a file.
#import "../src-tauri/src/print_macos.m"

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        if (argc != 3 && argc != 4) return 2;
        [NSApplication sharedApplication];
        NSData *bytes = [NSData dataWithContentsOfFile:[NSString stringWithUTF8String:argv[1]]];
        NSPrintOperation *operation = AzeoPrintOperation(bytes);
        if (!operation) return 3;
        // The modal test cancels only this process's print panel. The File
        // disposition below also keeps the QA operation off any physical queue.
        BOOL testPanel = argc == 4 && strcmp(argv[3], "--cancel-panel") == 0;
        __block BOOL observed = NO;
        if (testPanel) {
            NSTimer *timer = [NSTimer timerWithTimeInterval:0.2 repeats:YES block:^(NSTimer *tick) {
                if (NSApp.modalWindow != nil) {
                    observed = YES;
                    [tick invalidate];
                    [NSApp stopModalWithCode:NSModalResponseCancel];
                }
            }];
            [[NSRunLoop currentRunLoop] addTimer:timer forMode:NSRunLoopCommonModes];
        }
        operation.showsPrintPanel = testPanel;
        operation.showsProgressPanel = NO;
        operation.printInfo.jobDisposition = NSPrintSaveJob;
        operation.printInfo.dictionary[NSPrintJobSavingURL] = [NSURL fileURLWithPath:[NSString stringWithUTF8String:argv[2]]];
        BOOL sent = [operation runOperation];
        if (testPanel) return observed && !sent ? 0 : 5;
        return sent ? 0 : 4;
    }
}
