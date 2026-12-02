/nuxel/tools/s10plus/a45/nuxel-pwa-host.c:2692:3: warning: 'webkit_web_view_run_javascript_finish' is deprecated: Use 'webkit_web_view_evaluate_javascript_finish' instead [-Wdeprecated-declarations]
 2692 |   WebKitJavascriptResult *jr = webkit_web_view_run_javascript_finish(WEBKIT_WEB_VIEW(src), res, &err);
      |   ^~~~~~~~~~~~~~~~~~~~~~
In file included from /usr/include/webkitgtk-4.1/webkit/WebKitPrintOperation.h:29,
                 from /usr/include/webkitgtk-4.1/webkit2/webkit2.h:74,
                 from /nuxel/tools/s10plus/a45/nuxel-pwa-host.c:27:
/usr/include/webkitgtk-4.1/webkit/WebKitWebView.h:542:1: note: declared here
  542 | webkit_web_view_run_javascript_finish                (WebKitWebView             *web_view,
      | ^~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
/nuxel/tools/s10plus/a45/nuxel-pwa-host.c: In function 'ui_eval_blocking':
/nuxel/tools/s10plus/a45/nuxel-pwa-host.c:2724:3: warning: 'webkit_web_view_run_javascript' is deprecated: Use 'webkit_web_view_evaluate_javascript' instead [-Wdeprecated-declarations]
 2724 |   webkit_web_view_run_javascript(g_main_view, expr, NULL, ui_eval_reply, NULL);
      |   ^~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
/usr/include/webkitgtk-4.1/webkit/WebKitWebView.h:536:1: note: declared here
  536 | webkit_web_view_run_javascript                       (WebKitWebView             *web_view,
      | ^~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
/nuxel/tools/s10plus/a45/nuxel-pwa-host.c: In function 'action_perform':
/nuxel/tools/s10plus/a45/nuxel-pwa-host.c:1509:36: warning: '%03ld' directive output may be truncated writing between 3 and 14 bytes into a region of size between 1 and 32 [-Wformat-truncation=]
 1509 |   snprintf(stamp, sizeof stamp, "%s%03ldZ", base, now.tv_nsec / 1000000L);
      |                                    ^~~~~
In function 'nuxel_capture_screenshot',
    inlined from 'action_perform' at /nuxel/tools/s10plus/a45/nuxel-pwa-host.c:1778:9:
/nuxel/tools/s10plus/a45/nuxel-pwa-host.c:1509:33: note: directive argument in the range [-9223372036854, 9223372036854]
 1509 |   snprintf(stamp, sizeof stamp, "%s%03ldZ", base, now.tv_nsec / 1000000L);
      |                                 ^~~~~~~~~~
/nuxel/tools/s10plus/a45/nuxel-pwa-host.c:1509:3: note: 'snprintf' output between 5 and 47 bytes into a destination of size 32
 1509 |   snprintf(stamp, sizeof stamp, "%s%03ldZ", base, now.tv_nsec / 1000000L);
      |   ^~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Package json-glib-1.0 was not found in the pkg-config search path.
Perhaps you should add the directory containing `json-glib-1.0.pc'
to the PKG_CONFIG_PATH environment variable
Package 'json-glib-1.0' not found
Package json-glib-1.0 was not found in the pkg-config search path.
Perhaps you should add the directory containing `json-glib-1.0.pc'
to the PKG_CONFIG_PATH environment variable
Package 'json-glib-1.0' not found
/nuxel/shell/nuxel-shell/nuxel-contacts/main.c:12:10: fatal error: adwaita.h: No such file or directory
   12 | #include <adwaita.h>
      |          ^~~~~~~~~~~
compilation terminated.
Error: Process completed with exit code 1.
