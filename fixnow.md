connect to wifi ssh use key ~wicked/.ssh/wicked_wqn_id_rsa to connect to nuxel. use root user
 and IP 10.11.12.99.

 make sure USB networking works properly and uses its own IP subnet make it use 10.100.10.x, make USB SSH use that as well not zerotier hehe. I now see the phone has IP 10.15.19.1 even though we set the subnet to 10.100.10.0/24 and I can actually reach 10.100.10.1 from my macbook and my macbook jas 10.100.10.2 but still not working. fix this and make subnet configurable and make sure the phone will take that subnet with .1 on the end as IP (or make it configurable as well please in the settings actually)

make sure USB tethering works, it is now connected over USB so you can test it on my macbook please do NOT disable my wifi on my macbook as I'm working, just test the usb tethering by using ping over that specific interface. when trying to activate tethering now it says failed usb interface did not acquire its address, although I do get an IP-address on my macbook, but no internet. probably due to that IP conflict. and when trying to activate usb networking it says usbnet failed, only the validated CDC-ECM function is supported. also name the USB network NuxNet.

fix the application icons so the gtk and flatpak apps do have that same rounded square background behind their original app icon so all icons have the same shape but they do use their original icons. and make nuxel icons also more colorful not like we have not but really full color just like gtk and flatpak please.

fix usb-c earphones and add the output in sound settings please (and also the microphone input from the earphones) fix this. do NOT break existing audio and microphone or USB-c to HDMI audio or any other functionality please.

make sure USB networking works properly and uses its own IP subnet make it use 10.100.10.x, make USB SSH use that as well not zerotier hehe. I now see the phone has IP 10.15.19.1 even though we set the subnet to 10.100.10.0/24 and I can actually reach 10.100.10.1 from my macbook and my macbook jas 10.100.10.2 but still not working. fix this and make subnet configurable and make sure the phone will take that subnet with .1 on the end as IP (or make it configurable as well please in the settings actually)

make sure USB tethering works, it is now connected over USB so you can test it on my macbook please do NOT disable my wifi on my macbook as I'm working, just test the usb tethering by using ping over that specific interface. when trying to activate tethering now it says failed usb interface did not acquire its address, although I do get an IP-address on my macbook, but no internet. probably due to that IP conflict. and when trying to activate usb networking it says usbnet failed, only the validated CDC-ECM function is supported. also name the USB network NuxNet.

then make sure XRDP and VNC work as well properly. XRDP doesnt work at all at the moment, and VNC seems to work but as soon as I see the screen it instantly disconnects on my Jump Desktop app on my mac. you are allowed to control my mac. fix it and save the nux-rdp and nux-vnc so they directly work next time. open the VNC sscreen for now and keep it open on my macbook. 

and make sure we can ALWAYS start and stop the:
- usb ssh app and console
- usb live serial console
- wifi ssh console
- XRDP application for remote desktop
- VNC application for remote desktop

and also add restart service buttons to them please. and make it configurable over wifi or usb net, its now unclickable and says blocked but its not blocked we are there already.


and DO make sure the state is preserved over a reboot so if we turn it on and reboot its still turned on. and when we stop them and reboot they are stopped on boot.

remove scrcpy and all traces of it we can only use this on android not here.

make sure ALL those console services except USB SSH and USB SERIAL LIVE CONSOLE (as they are physical and with start/stop thas enough) listen ONLY on the Zerotier IP-address 10.11.12.99 so add delays/dependencies if required as SSH tends to break when only listening on Zerotier IP as SSH starts too early usually. make sure all these start AFTER zerotier has an IP-address so the services will start properly when we started them and reboot.

then make sure the apps drawer is smooth and the phone is smooth no performance bottlenecks.

make sure sound works as its broken again now...

and recorder as well microphone seems to work when recording but cannot play it back again.

and make sure microphone works in flatpak and gtk apps as well signal crashes with an error and ferdium/zapzap have borked recordings when using mic.

and make sure we hear the ./assets/nuxel-boot-audio.mp3 when booting the phone

then fix the graphics acceleration fully please, test it by starting Stremio and then play a Parks and Resident episode so we can ssee it play smoothly. make everything use GPU acceleration by default with fallback to software/current renderer by default so they always work properly.

then make a full summary but as detailed as possible for the exact states the following components are in now, so we can decide how we will fix those:
- NFC
- fingerprint scanner
- sensors for auto-rotation mode
- mobile networking
- camera

and save this as ./final-state-components.md

then please clean up the repo by removing all temporary crap, please merge CHANGELOG.md and RELEASE-NOTES.md to only CHANGELOG.md, and move all other documentation to ./docs except the README.md. from the README.md we can link to the others. update ALL the documentation to the current state of Nuxel please and version-bump the whole repo to v0.8.6-beta and update the VERSION file as well, then git add commit push all of it as feature branch to github, merge everything via a PR to main and create that v0.8.6-beta tag please and trugger the github workflow release build, and make sure it builds exactly the most recent/latest version we have now, and also make sure this version is deployed to the live phone as well. then make sure the github workflow is busy, do not keep monitoring just tell me when done and reboot the phone when finished.
