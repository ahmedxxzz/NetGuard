import time, re, hashlib, xml.etree.ElementTree as ET, requests, urllib3
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import ssl
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Solve the Probelm of The SSL Certification
class TLSAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        """enable TLS Version 1 and disable certificate verification .
        """
        context = ssl.SSLContext(ssl.PROTOCOL_TLSv1)
        context.set_ciphers('DEFAULT:@SECLEVEL=1')
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        kwargs['ssl_context'] = context
        retries = Retry(total=5, backoff_factor=0.1, status_forcelist=[500, 502, 503, 504] )
        kwargs['retries'] = retries

        super(TLSAdapter, self).init_poolmanager(*args, **kwargs)


class ControllRouter:
    def __init__(self,username,password,host="192.168.1.1"):
        self.username = username
        self.password = password
        self.host = host
        self.session = requests.Session()
        self.session.mount('https://', TLSAdapter())
        self.session.verify = False
        self.session.headers.update({"Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7","User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.6533.100 Safari/537.36","Accept-Encoding": "gzip, deflate, br","Priority": "u=0, i",})
        self.session.cookies.set("_TESTCOOKIESUPPORT", "1")



    ############ Helping Methods #############
    def timestamp_ms(self):
        current_time_s = time.time()

        timestamp_ms = int(current_time_s * 1000)
        return timestamp_ms


    def extract_xml_root_number(self, xml_string):
        pattern = rb"<ajax_response_xml_root>(\d+)</ajax_response_xml_root>"
        match = re.search(pattern, xml_string)
        if match:
            return match.group(1).decode("utf-8")
        return None


    def extract__sessionTmpToken(self, request):
        start = (request.find('_sessionTmpToken = "') + 1)
        end = request.find( '";', start)
        line = request[start:end]

        return bytes(line[line.find('"') + 1 :], "utf-8").decode("unicode_escape")


    def extract_macs_from_ajax(self, ajax_response):
        devices_data = []
        root = ET.fromstring(ajax_response)
        access_dev_id = root.find('OBJ_ACCESSDEV_ID')
        if access_dev_id is not None:
            for instance in access_dev_id.findall('Instance'):
                device = {}
                
                for i in range(0, len(instance), 2):
                    para_name_element = instance[i]      # <ParaName>
                    para_value_element = instance[i+1]  #  <ParaValue>

                    device[para_name_element.text] = para_value_element.text

                devices_data.append(device)

        return devices_data



    ############ Authentication Methods ############
    def Login(self):
        try:
            response = self.session.get(url=f"https://{self.host}/function_module/login_module/login_page/logintoken_lua.lua?_={self.timestamp_ms()}",verify=False,)
            the_hashed_Pass = hashlib.sha256(self.password.encode("utf-8") + self.extract_xml_root_number(response.content).encode("utf-8")).hexdigest()

            
            response = self.session.post(f"https://{self.host}/", verify=False, data={"Username": self.username,"Password": the_hashed_Pass,"Frm_Logintoken": "","action": "login","captchaCode": "",},)
            return True

        except requests.exceptions.RequestException as e:
            return False


    def logout(self,):
        """Perform logout"""
        try:
            response= self.session.post(f"https://{self.host}/",verify=False, data={"IF_LogOff": "1", "IF_LanguageSwitch": ""})
        except requests.exceptions.RequestException as e:
            return



    ##############################################
    def add_Mac_to_the_whitelist(self, name=None, Mac=None, SSID=1):
        """add a mac to the whitelist

        Args:
            name (String): the name of the device to add. Defaults to None.
            Mac (String): the mac of the device to add. Defaults to None.
            SSID (int): the ssid number to add the device to. Defaults to 1.

        Returns:
            boolean: true if the operation successed
        """
        ## Request 1 Wlan_Advanced 
        response = self.session.get(f"https://{self.host}/getpage.lua?pid=123&nextpage=Localnet_WlanAdvanced_t.lp&Menu3Location=0&_={self.timestamp_ms()}",verify=False)
        response = self.session.post(
            f"https://{self.host}/common_page/Localnet_WlanAdvanced_MACFilterRule_lua.lua",verify=False,
            data={
                "IF_ACTION": "Apply",
                "_InstID": "-1",
                "MACAddress": Mac,
                "Name": name,
                "Interface": f"DEV.WIFI.AP{SSID}",
                "Btn_cancel_MACFilterRule": "",
                "Btn_apply_MACFilterRule": "",
                "_sessionTOKEN": self.extract__sessionTmpToken(response.text),
            },
        )
        if response.status_code == 200:
            return True
        else:
            return False


    def get_whitelisted_Macs(self) :
        """Retrieve MAC filter list"""
        try:
            ## Request 1 Wlan_Advanced
            self.session.get(f"https://{self.host}/getpage.lua?pid=123&nextpage=Localnet_WlanAdvanced_t.lp&Menu3Location=0&_={self.timestamp_ms()}",verify=False)

            ## Request 2  Wlan_Advanced -->>>>> Access Control-Rule Configuration

            response = self.session.get(f"https://{self.host}/common_page/Localnet_WlanAdvanced_MACFilterRule_lua.lua?_={self.timestamp_ms()}",verify=False)
            response.raise_for_status()

            def All_Mac(xml_data):
                root = ET.fromstring(xml_data)

                two_dimensional_list = []

                for instance in root.findall(".//Instance"):
                    instance_data = {}
                    for i in range(0, len(instance), 2):
                        para_name = instance[i].text
                        para_value = instance[i + 1].text
                        instance_data[para_name] =  para_value
                    two_dimensional_list.append(instance_data)
                return two_dimensional_list

            All_Macs = All_Mac(response.text)
            # two dimential list for all macs
            return All_Macs 
        except (ET.ParseError, requests.exceptions.RequestException) as e:
            print(f"Failed to retrieve MAC filters: {e}")
            return []


    def delete_Mac_from_the_whitelist(self, name=None, Mac=None, SSID=1):
        """delete a mac from the whitelist 

        Args:
            name (String): the name of the device to delete. Defaults to None.
            Mac (String): the mac of the device to delete. Defaults to None.
            SSID (int): the SSID number to delete the device from . Defaults to 1.

        Returns:
            Bool: true if the operation successed 
        """
        all_Macs = self.get_whitelisted_Macs()
        ## Request 1 Wlan_Advanced
        response = self.session.get(f"https://{self.host}/getpage.lua?pid=123&nextpage=Localnet_WlanAdvanced_t.lp&Menu3Location=0&_{self.timestamp_ms()}",verify=False)
        InstID, Name, mac  = None, None, None

        # Find the matching item
        for item in all_Macs:
            for sub_item in item:
                if (name and sub_item.get("Name") == name) or (
                    Mac and sub_item.get("MACAddress") == Mac
                ):
                    InstID = item[0]["_InstID"]
                    mac = item[1]["MACAddress"]
                    Name = item[2]["Name"]
                    print("Found")
                    break
            if InstID:
                break

        if not InstID:
            print("Not Found")
            return 

        response = self.session.post(
            f"https://{self.host}/common_page/Localnet_WlanAdvanced_MACFilterRule_lua.lua",verify=False,
            data={
                "IF_ACTION": "Delete",
                "_InstID": InstID,
                "MACAddress": mac,
                "Name": Name,
                "Interface": f"DEV.WIFI.AP{SSID}",
                "Btn_cancel_MACFilterRule": "",
                "Btn_apply_MACFilterRule": "",
                "_sessionTOKEN": self.extract__sessionTmpToken(response.text),
            },
        )

        return True


    def Connect_Disconnect_LAN_PORTS(self, ports_to_close=[1, 1, 1, 1, 1, 1]):
        """connect and disconnect lan ports

        Args:
            ports_to_close (list): give the list of ports with 1 for open and 0 for close. Defaults to [1, 1, 1, 1, 1, 1].
        """
        # Get LAN Settings 
        response = self.session.get(f"https://{self.host}/getpage.lua?pid=123&nextpage=Localnet_LanMgrIpv4_t.lp&Menu3Location=0&_={self.timestamp_ms()}",verify=False)


        # Disconnect The Lan 1
        data = {
            "IF_ACTION": "Apply",
            "_InstNum": "6",
            "_InstID_0": "DEV.BRIDGING.BR1.BRPORT2",
            "ProcFlag_0": f"{ports_to_close[0]}",
            "_InstID_1": "DEV.BRIDGING.BR1.BRPORT3",
            "ProcFlag_1": f"{ports_to_close[1]}",
            "_InstID_2": "DEV.BRIDGING.BR1.BRPORT4",
            "ProcFlag_2": f"{ports_to_close[2]}",
            "_InstID_3": "DEV.BRIDGING.BR1.BRPORT5",
            "ProcFlag_3": f"{ports_to_close[3]}",
            "_InstID_4": "DEV.BRIDGING.BR1.BRPORT6",
            "ProcFlag_4": f"{ports_to_close[4]}",
            "_InstID_5": "DEV.BRIDGING.BR1.BRPORT7",
            "ProcFlag_5": f"{ports_to_close[5]}",
            "_InstID": "",
            "Btn_cancel_DHCPPortService": "",
            "Btn_apply_DHCPPortService": "",
            "_sessionTOKEN": self.extract__sessionTmpToken(response.text),
        }
        res = self.session.post(f"https://{self.host}/common_page/Localnet_LanMgrIpv4_DHCPPortService_lua.lua", verify=False, data=data )

        print(res.text)


    def get_connected_Macs(self):
        """get the MACs of connected devices 

        Returns:
            list of dict: [{"Wlan": {HostName : ahmed, MACAddress: 00:11:22:33:44:55, IPAddress : 237.84.2.178}, ....}, {"Lan": {HostName : ahmed, MACAddress: 00:11:22:33:44:55, IPAddress : 237.84.2.178}, ....}}]
        """
        ## Request 1 local network page
        response = self.session.get(f"https://{self.host}/getpage.lua?pid=123&nextpage=Localnet_LocalnetStatusAd_t.lp&Menu3Location=0&_={self.timestamp_ms()}",verify=False)

        ## Request 2 macs
        response = self.session.get(f"https://{self.host}/common_page/Localnet_WLAN_AccessDev_lua.lua?_={self.timestamp_ms()}",verify=False)
        devices_data = []
        devices_data.append(
            {
                "Wlan": self.extract_macs_from_ajax(response.text)
                }
            )
        
        response = self.session.get(f"https://{self.host}/common_page/home_lanDevice_lua.lua?_={self.timestamp_ms()}",verify=False)
        
        devices_data.append(
            {
                "Lan": self.extract_macs_from_ajax(response.text)
                }
            )

        return devices_data


    def open_close_wifi(self, open_wifi=1):
        """open or close the wifi 

        Args:
            open_wifi (int, Mandatory): 1 if you want open the wifi , 0 if you want close the wifi. Defaults to 1.
        """
        ## Request 1 local network page
        response = self.session.get(f"https://{self.host}/getpage.lua?pid=123&nextpage=Localnet_LocalnetStatusAd_t.lp&Menu3Location=0&_={self.timestamp_ms()}",verify=False)
        
        
        ## Request 2 get session token
        response = self.session.get(f"https://{self.host}/getpage.lua?pid=123&nextpage=Localnet_WlanBasicAd_t.lp&Menu3Location=0&_={self.timestamp_ms()}",verify=False)
        session_token = self.extract__sessionTmpToken(response.text)
        
        ## Request 3 open\close wifi
        
        data = {
            "IF_ACTION": "Apply",
            "RadioStatus": "",
            "_InstID_0": "DEV.WIFI.RD1",
            "Band_0": "2.4GHz",
            "RadioStatus_0": f"{open_wifi}",
            "_InstID": "",
            "Band": "",
            "Btn_cancel_WlanBasicAdConf": "",
            "Btn_apply_WlanBasicAdConf": "",
            "_sessionTOKEN": session_token
        }
        response = self.session.post(f"https://{self.host}/common_page/Localnet_WlanBasicAd_OnOff_lua.lua", verify=False, data=data)

