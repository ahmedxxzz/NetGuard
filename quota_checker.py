import requests
import json



class QuotaChecker:
    def __init__(self, lnd_number, lnd_pass):
        # Your credentials
        self.lnd_pass = lnd_pass
        self.acctId = "FBB" + lnd_number[1:]
        self.session = requests.Session()
        self.csrftoken = ""
        self.groupId = ""
        self.actualRemain_quota = 0
        self.used_quota = 0
        self.run()

    def run(self):
        if self.Login():
            self.get_quota_detailes()
            

    def Login(self):
        try:
            print("#### Start Login to my.te.eg ####\n")
            # Step 1: Make an initial request to obtain the cookies
            initial_url = "https://api-my.te.eg/echannel/service/besapp/base/rest/busiservice/v1/common/querySysParams"
            initial_headers = {
                    "Accept": "application/json, text/plain, */*",
                    "Accept-Encoding": "gzip, deflate, br, zstd",
                    "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "Content-Type": "application/json",
                    "Host": "api-my.te.eg",
                    "Origin": "https://api-my.te.eg",
                    "Pragma": "no-cache",
                    "Referer": "https://api-my.te.eg/echannel/",
                    "Sec-Fetch-Dest": "empty",
                    "Sec-Fetch-Mode": "cors",
                    "Sec-Fetch-Site": "same-origin",
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                    "channelId": "702",
                    "csrftoken": "",
                    "delegatorSubsId": "",
                    "isCoporate": "false",
                    "isMobile": "false",
                    "isSelfcare": "true",
                    "languageCode": "en-US",
                    "sec-ch-ua": "\"Google Chrome\";v=\"125\", \"Chromium\";v=\"125\", \"Not.A/Brand\";v=\"24\"",
                    "sec-ch-ua-mobile": "?0",
                    "sec-ch-ua-platform": "\"Windows\""
                }
            initial_response = self.session.post(initial_url, headers=initial_headers, json={})
            initial_response.raise_for_status()


            # Step 2: Use the obtained cookies to make the authentication request
            auth_url = "https://api-my.te.eg/echannel/service/besapp/base/rest/busiservice/v1/auth/userAuthenticate"
            auth_headers = {
                "Accept": "application/json, text/plain, */*",
                "Accept-Encoding": "gzip, deflate, br, zstd",
                "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
                "Connection": "keep-alive",
                "Content-Type": "application/json",
                "Host": "api-my.te.eg",
                "Origin": "https://api-my.te.eg",
                "Referer": "https://api-my.te.eg/echannel/",
                "Sec-Fetch-Dest": "empty",
                "Sec-Fetch-Mode": "cors",
                "Sec-Fetch-Site": "same-origin",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                "channelId": "702",
                "csrftoken": "",
                "delegatorSubsId": "",
                "isCoporate": "false",
                "isMobile": "false",
                "isSelfcare": "true",
                "languageCode": "en-US",
                "sec-ch-ua": "\"Google Chrome\";v=\"125\", \"Chromium\";v=\"125\", \"Not.A/Brand\";v=\"24\"",
                "sec-ch-ua-mobile": "?0",
                "sec-ch-ua-platform": "\"Windows\""
            }

            auth_payload = {"acctId": self.acctId, "appLocale": "en-US", "password": self.lnd_pass, "isSelfcare":"Y", "isMobile":"N", "recaptchaToken":""}

            # Make the authentication request using the same session (which includes the cookies)
            auth_response = self.session.post(auth_url, headers=auth_headers, json=auth_payload)
            auth_response.raise_for_status()
            self.auth_data = auth_response.json()
            if self.auth_data['header']['retCode'] == "0":
                self.csrftoken = self.auth_data['body']["token"]
                self.subID = self.auth_data['body']['subscriber']['subscriberId']
                print(f"\t#>> Login successful")
                return True
            else:
                print(f"\t>> self.auth_data: {self.auth_data}\n\t>>Check your username and password")
                return False
        except Exception as e:
            print(f"\t>> Login failed, the error is: {e}")
            return False


    def get_groupid(self):
        """
        get groupid , which important for Grouped Quota
        """
        print("#### Start get groupid Method #####\n")
        # get groupid from subID
        get_groupid_url = 'https://api-my.te.eg/echannel/service/besapp/base/rest/busiservice/cz/v1/customer/getGroupSubscribers'
        payload = {"memberSubsId":self.subID,"isSignIn":'true'}
        get_groupid_headers = {
            "Accept": "application/json, text/plain, */*",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
            "Connection": "keep-alive",
            "Content-Type": "application/json",
            "Origin": "https://api-my.te.eg",
            "Referer": "https://api-my.te.eg/echannel/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            "channelId": "702",
            "csrftoken": self.csrftoken,
            "delegatorSubsId": "",
            "isCoporate": "false",
            "isMobile": "false",
            "isSelfcare": "true",
            "languageCode": "en-US",
            "sec-ch-ua": "\"Google Chrome\";v=\"125\", \"Chromium\";v=\"125\", \"Not.A/Brand\";v=\"24\"",
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": "\"Windows\""
        }
        get_groupid_response = self.session.post(get_groupid_url, headers=get_groupid_headers, json=payload)
        get_groupid_response.raise_for_status()  # Ensure the request was successful
        self.groupId = get_groupid_response.json()['body']['subscriberList'][0]['groupId']
        if self.groupId:
            print(f"\t>> Getting GroupId Successful\n")
            return True
        else:
            print(f"\t>> Getting GroupId Failed\n")
            return False


    def get_offers(self):
        """Used for ungrouped offers
        """
        get_offers_url = "https://api-my.te.eg/echannel/service/besapp/base/rest/busiservice/cz/v1/auth/getSubscribedOfferings"
        get_offers_headers = {
            "Accept": "application/json, text/plain, */*",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
            "Connection": "keep-alive",
            "Content-Type": "application/json",
            "Origin": "https://api-my.te.eg",
            "Referer": "https://api-my.te.eg/echannel/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            "channelId": "702",
            "csrftoken": self.csrftoken,
            "delegatorSubsId": "",
            "isCoporate": "false",
            "isMobile": "false",
            "isSelfcare": "true",
            "languageCode": "en-US",
            "sec-ch-ua": "\"Google Chrome\";v=\"125\", \"Chromium\";v=\"125\", \"Not.A/Brand\";v=\"24\"",
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": "\"Windows\""
        }

        get_offers_payload = {
            "msisdn": self.acctId,
            "numberServiceType": "FBB",
            "groupId": ""
        }

        # Make the request to get subscribed offeringsc
        get_offers_response = self.session.post(get_offers_url, headers=get_offers_headers, json=get_offers_payload)
        get_offers_data = get_offers_response.json()

        if get_offers_data['header']['retCode'] == "0":
            offerID = get_offers_data["body"]["offeringList"][0]["mainOfferingId"]

            quota_details_url = "https://api-my.te.eg/echannel/service/besapp/base/rest/busiservice/cz/cbs/bb/queryFreeUnit"

            quota_details_headers = {
            "Accept": "application/json, text/plain, */*",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
            "Connection": "keep-alive",
            "Content-Type": "application/json",
            "Origin": "https://api-my.te.eg",
            "Referer": "https://api-my.te.eg/echannel/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            "channelId": "702",
            "csrftoken": self.csrftoken,
            "delegatorSubsId": "",
            "isCoporate": "false",
            "isMobile": "false",
            "isSelfcare": "true",
            "languageCode": "en-US",
            "sec-ch-ua": "\"Google Chrome\";v=\"125\", \"Chromium\";v=\"125\", \"Not.A/Brand\";v=\"24\"",
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": "\"Windows\""
        }
            quota_details_payload = {"subscriberId":self.subID,"mainOfferId":offerID}

            quota_details_response = self.session.post(quota_details_url, headers=quota_details_headers, json=quota_details_payload)
            quota_details_data = quota_details_response.json()
            print(f"quota_details_data: {quota_details_data}")

            if quota_details_data['header']['retCode'] == "0" and len(quota_details_data['body']) > 0:
                qoutaBody = quota_details_data['body'][0]

                offerName = qoutaBody["offerName"]
                totalGB = qoutaBody["total"]
                usedGB = qoutaBody["used"]
                remainGB = qoutaBody["remain"]
                usagePrc = usedGB/totalGB*100

                print(f"{offerName}\n{remainGB} / {totalGB}  Remaining ({usagePrc:.2f}% Used)\n")

            else:
                print(json.dumps(quota_details_data))
        else:
            print(json.dumps(get_offers_data))


    def get_quota_detailes(self):
        try:
            # Get GroupID
            self.get_groupid()
            print(f"#### Start Get Quota Details Method ####\n")
            quota_url = "https://api-my.te.eg/echannel/service/besapp/base/rest/busiservice/cz/cbs/bb/queryFreeUnit"

            quota_headers = {
                "Accept": "application/json, text/plain, */*",
                "Accept-Encoding": "gzip, deflate, br, zstd",
                "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
                "Connection": "keep-alive",
                "Content-Type": "application/json",
                "Origin": "https://api-my.te.eg",
                "Referer": "https://api-my.te.eg/echannel/",
                "Sec-Fetch-Dest": "empty",
                "Sec-Fetch-Mode": "cors",
                "Sec-Fetch-Site": "same-origin",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                "channelId": "702",
                "csrftoken": self.csrftoken,
                "delegatorSubsId": "",
                "isCoporate": "false",
                "isMobile": "false",
                "isSelfcare": "true",
                "languageCode": "en-US", }
            quota_payload = {"groupId":self.groupId,"needQueryPoint":'true'}
            quota_response = self.session.post(quota_url, headers=quota_headers, json=quota_payload)
            self.quota_data = quota_response.json()
            self.actualRemain_quota = next((item['actualRemain'] for item in self.quota_data['body'] if item['tabName'] == 'Home Internet'), None)
            self.used_quota = next((item['used'] for item in self.quota_data['body'] if item['tabName'] == 'Home Internet'), None)
            print(f"\tself.actualRemain_quota:{self.actualRemain_quota}\n\tself.used_quota:{self.used_quota}")
        
        except Exception as e:
            print(f"\tAn error occurred: {e}")

