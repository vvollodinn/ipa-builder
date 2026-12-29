// Minimal device smoke test. These declarations describe only the public calls
// used below. iOS supplies every framework implementation at launch.
typedef unsigned long UInt;
typedef struct { double x, y; } Point;
typedef struct { double width, height; } Size;
typedef struct { Point origin; Size size; } Rect;
@class NSString;
extern int UIApplicationMain(int, char **, NSString *, NSString *);

__attribute__((objc_root_class))
@interface NSObject
+ (id)new;
@end
@interface UIColor : NSObject
+ (id)colorWithRed:(double)r green:(double)g blue:(double)b alpha:(double)a;
+ (id)whiteColor;
@end
@interface UIView : NSObject
- (void)setBackgroundColor:(UIColor *)color;
- (void)setFrame:(Rect)rect;
- (Rect)bounds;
- (void)setAutoresizingMask:(UInt)mask;
- (void)addSubview:(UIView *)view;
@end
@interface UIViewController : NSObject
- (UIView *)view;
@end
@interface UIWindow : UIView
- (void)setRootViewController:(UIViewController *)controller;
- (void)makeKeyAndVisible;
@end
@interface UIScreen : NSObject
+ (UIScreen *)mainScreen;
- (Rect)bounds;
@end
@interface UIFont : NSObject
+ (id)boldSystemFontOfSize:(double)size;
@end
@interface UILabel : UIView
- (void)setFont:(UIFont *)font;
@end
@interface UIButton : UIView
- (void)setTitle:(NSString *)title forState:(UInt)state;
- (void)setTitleColor:(UIColor *)color forState:(UInt)state;
- (UILabel *)titleLabel;
- (void)addTarget:(id)target action:(SEL)action forControlEvents:(UInt)events;
@end
@interface NSString : NSObject
+ (id)stringWithFormat:(NSString *)format, ...;
@end

@interface TapDelegate : NSObject {
    UIWindow *_window;
    UInt count;
}
@property (nonatomic, retain) UIWindow *window;
@end
@implementation TapDelegate
@synthesize window = _window;

- (_Bool)application:(id)application didFinishLaunchingWithOptions:(id)options {
    _window = [UIWindow new];
    [_window setFrame:[[UIScreen mainScreen] bounds]];
    UIViewController *root = [UIViewController new];
    [_window setRootViewController:root];
    UIView *view = [root view];
    UIButton *button = [UIButton new];
    [button setFrame:[view bounds]];
    [button setAutoresizingMask:2 | 16]; // flexible width and height
    [[button titleLabel] setFont:[UIFont boldSystemFontOfSize:38]];
    [button setTitleColor:[UIColor whiteColor] forState:0];
    [button setBackgroundColor:[UIColor colorWithRed:0.12 green:0.15 blue:0.31 alpha:1]];
    [button setTitle:@"Tap to count" forState:0];
    [button addTarget:self action:@selector(tapped:) forControlEvents:1UL << 6];
    [view addSubview:button];
    [_window makeKeyAndVisible];
    return 1;
}

- (void)tapped:(UIButton *)sender {
    count++;
    [sender setTitle:[NSString stringWithFormat:@"Taps   %lu", count] forState:0];
    [sender setBackgroundColor:count % 2
        ? [UIColor colorWithRed:0.09 green:0.42 blue:0.37 alpha:1]
        : [UIColor colorWithRed:0.27 green:0.22 blue:0.72 alpha:1]];
}
@end

int main(int argc, char **argv) {
    @autoreleasepool { return UIApplicationMain(argc, argv, 0, @"TapDelegate"); }
}
