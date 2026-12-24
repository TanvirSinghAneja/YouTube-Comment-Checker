# YouTube-Comment-Checker
The following codes can be used to check certain keywords from YouTube channels rather than going threw all the videos


Steps to follow:

Search "google cloud console" and open the first link
(https://cloud.google.com/cloud-console)

This is what will appear. [Make sure you are logged into your google acount]
<img width="1912" height="385" alt="image" src="https://github.com/user-attachments/assets/9e0458ca-341c-451d-9af0-67a58544c93f" />

Then select console on the top right.

Once done a page like this will open
<img width="1912" height="840" alt="image" src="https://github.com/user-attachments/assets/5e56bee1-be84-457c-a23d-68be8a1dd85a" />

Then in the search bar just search youtube and select this option
<img width="1526" height="212" alt="image" src="https://github.com/user-attachments/assets/80483124-64b8-4003-94f0-709886e8aed8" />

A page like this will open and just click on enable
<img width="1897" height="855" alt="image" src="https://github.com/user-attachments/assets/e90aa4f2-37f2-49a9-88b7-4fab151ec26c" />

Once you click a page like this will open
<img width="1567" height="697" alt="image" src="https://github.com/user-attachments/assets/56d55176-0688-4336-ba90-be087700caa4" />

Then just select the credentials tab and select the option of show key. This is your youtube api key which you need to run the code.
<img width="1555" height="922" alt="image" src="https://github.com/user-attachments/assets/60374560-dec4-413b-8bcb-a58ab8d54c16" />

Just make sure that the API key is enabled when using the code and disable it once you are done.

!!!! Limits of the free plan
This is a completely free way to check the comment, but we have some restriction you must keep in mind.

* This API offers 10,000 units a day which refreshes every day at 1:30 PM IST.
  
* 50 videos can be fetched with 1 Unit.
  
* 100 comments getting fetched take 1 unit.

* (That means we can easily go threw 10,00,000 comments a day. If there are more you may get 403 quota error.)

* It will also take replies into consideration, but it is limited to just 5 replies per comment.


Now to get the channel id open you favorite youtube channel
for eg <img width="1380" height="800" alt="image" src="https://github.com/user-attachments/assets/31689091-292b-4d09-b2be-feeba2a87712" />

Then click on more and scroll down to the share channel option
<img width="722" height="837" alt="image" src="https://github.com/user-attachments/assets/3ab2cd24-118b-443f-a589-4529b5494c22" />

Then copy Channel ID

<img width="320" height="240" alt="image" src="https://github.com/user-attachments/assets/a1b3b324-ff8f-4596-b5a0-f10d03d36da0" />

Finally, just copy the entire code in the code.py file and you can run it in google colab. Just add your Youtube API key and channel Id of your choice.
