# Welcome to a very low effort SoftEtherVPN GUI

## Description

This is a very basic GUI written in Pythin using TKinter which allows some of the basic functions of SoftEther VPN to be interacted with using GUI elements instead of using the "vpncmd" interface. **This is not a replacement for that as it does not have all the functions added as UI elements.** This utility also fixes an issue where linux clients are handed only IPv6 addresses and the vpn network interface gets added as a default route, meaning you lose internet access. The .sh file, when run from the Python GUI fixes this by disabling IPv6 to that vpn interface, requesting a new IPv4 address from the VPN's DHCP server using the dhclient package and deleting the default route added by SoftEther VPN. This utility is written for Fedora and has only been tested on Fedora, some functions might not be available or work out of the box with other distro's.

## Usage instructions:

1. Download and install the latest version of SoftEther VPN client software for linux from: https://www.softether-download.com/?product=softether
2. Git clone the releas files into the **vpnclient** folder wherever you installed it. 
3. Make both the .py and .sh file executable with permissions and give the necessary groups and users read/write/execute permissions 
4. Run the softether_gui.py file and hit **Start vpnclient**, you will be prompted for your sudo password. 
5. Enter all of your credentials and server connection information, hit **Save Settings** to write the information to .softether_gui_config.json which is automatically generated. **WARNING:** *Your password is saved in plain text in the .json file*
6. Hit connect and then Configure Interface. In the console output you should then only see your original default route listed along with your new IPv4 address further up in the output.
7. The status button gives the output of the AccountStatusGet command.



*This project was made with some help from AI since I am a very novice coder. I did read through the code and test run it multiple times on multiple machines with no issues.*
