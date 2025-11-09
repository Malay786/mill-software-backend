from django.core.management.base import BaseCommand
from apps.parties.models import Party


class Command(BaseCommand):
    help = 'Import parties from predefined data'

    def handle(self, *args, **options):
        # Party data: [Number, Particulars, Address, State, Country, Registration Type, GSTIN/UIN, PAN/IT No]
        parties_data = [
            [1, "Aacharan Enterprises Pvt Ltd", "Modern Complex, Opp Kailash Parbat Restaurant, Near by Celebration Mall, Udaipur", "Rajasthan", "India", "Regular", "08AACCS6084P1ZN", ""],
            [2, "Abdul Hussain Mamu Ji Bhaijeewala & Co.", "Shop N0.A/95,New Whole Sale Market Madhapar, Highway Bhuj (Kutch)", "Gujarat", "India", "Regular", "24AADFA3210F1ZB", "AADFA3210F"],
            [3, "Agarsen Trading Company", "Ragunathpura,, PINAHAT(Distt.Agra)", "Uttar Pradesh", "India", "Regular", "09AGJPK7418D1ZC", "AGJPK7418D"],
            [4, "Agarwal Food Industries", "Peer Kalyani, 19/88, Motilal Nehru Road, Agra", "Uttar Pradesh", "India", "Regular", "09ABGPA3313H2Z4", ""],
            [5, "Agarwal Traders", "Agra Mathura Road,Runkata(Agra)", "Uttar Pradesh", "India", "Regular", "09AELPA3951K1ZB", "AELPA3951K"],
            [6, "Agarwal Trading Company", "Sadar Bazar., MAKRANA", "Rajasthan", "India", "Regular", "08AHIPA0213G1Z2", ""],
            [7, "Ajay Kumar", "Kailash Road,, Baldev(Distt.Mathura)", "Uttar Pradesh", "India", "Regular", "09APQPA9657J1Z6", "APQPA9657J"],
            [8, "Ajay Kumar Vijay Kumar", "Motiganj, Agra.", "Uttar Pradesh", "India", "Regular", "09ACPPG2036B1ZY", "ACPPG2036B"],
            [9, "A. K. Agro Foods", "Behind Mandi Samiti, Vill.Chintapur, Hathras-204101", "Uttar Pradesh", "India", "Regular", "09ABTFA2980R1ZD", "ABTFA2980R"],
            [10, "A.K.Grah Udyog", "00.B.H.Oil Mill Compound,Chamar Gate., HATHRAS", "Uttar Pradesh", "India", "Regular", "09CVJPK8863R1ZB", ""],
            [11, "A.K TRADERS", "Near Reshma Nursing Home Rehpura, Bareilly- 243001", "Uttar Pradesh", "India", "Regular", "09CYUPK7357J1ZF", ""],
            [12, "Alok Kumar Singhal", "Mandi Dan Ganj,, Khurja", "Uttar Pradesh", "India", "Regular", "09AIAPS2456E1ZA", "AIAPS2456E"],
            [13, "Amar Traders", "Baldeo , Mathura", "Uttar Pradesh", "India", "Regular", "09AOJPA6086R2Z5", "AOJPA6086R"],
            [14, "Amazon", "Khasra No 472 & others, Bhokapur,, Sarojani Nagar, Bhokapur, Lucknow", "Uttar Pradesh", "India", "e-Commerce Operator", "09AAICA3918J1ZG", ""],
            [15, "Ambica Agrovate", "16 Punjabi Bagh, Kardhana Road,, Ambala Cantt.", "Not Applicable", "Not Applicable", "", "", ""],
            [16, "Amit Trading Co,Khurja", "Dan Ganj Mandi,Khurja", "Uttar Pradesh", "India", "Regular", "09ADAPA2870P1ZE", ""],
            [17, "AMRUTA PAPAD PRODUCTS PRIVATE LIMITED", "KHATA NO 46, BLOCK NO 22, PLOT NO 06,, BEHIND MARUTI NANDAN HOTEL, OPP., RAMDEV SPICE WORLD, CHANGODAR,, Ahmedabad, Gujarat, 382213", "Gujarat", "India", "Regular", "24AASCA9034D1ZO", "AASCA9034D"],
            [18, "Am Tech Engineering Corporation", "Plot N0.842,Sector-69,IMT,Faridabad., Haryana.", "Haryana", "India", "Regular", "06AANFA2026K1ZK", ""],
            [19, "Anantajit Dairy Farm", "Village Daulatpur Lakhanamai, Daulatpur", "Uttar Pradesh", "India", "Unregistered/Consumer", "", "ACCFA6458N"],
            [20, "Anil Kumar Purwar", "21-Raj Marg Jawahar Ganj, Orai", "Uttar Pradesh", "India", "Regular", "09AJYPP2343Q1Z4", "AJYPP2343Q"],
            [21, "Ankit Traders", "Batasha Bazaar, Bhind", "Madhya Pradesh", "India", "Regular", "23BGOPJ5473P1ZP", ""],
            [22, "Anmol Industries Ltd", "38A,Udyog Vihar Surajpur, Greater Noida-201306", "Uttar Pradesh", "India", "Regular", "09AADCB9169P1ZT", "AADCB9169P"],
            [23, "Annapurna Agencies", "Anaj Mandi,, KARAULI (Raj.)", "Rajasthan", "India", "Regular", "08CNMPS6941R1ZR", "CNMPS6941R"],
            [24, "Annapurna Agency", "Anaj Mandi,, Karauli", "Rajasthan", "India", "Regular", "08CNMPS6941R1ZR", "CNMPS6941R"],
            [25, "Arjun Prasad & Sons", "Wazirganj Crossing., AONLA(Distt.Bareilly)", "Uttar Pradesh", "India", "Regular", "09ARHPN7748N1ZU", ""],
            [26, "Aryan Enterprises", "NAI BASTI, FIROZABAD, Firozabad, Uttar Pradesh, 283203", "Uttar Pradesh", "India", "Regular", "09AFPPJ7816K1ZS", "AFPPJ7816K"],
            [27, "Ashoka Marketing Company", "04 Janakpuri GMS Road, Dehradun (Uttarakhand)", "Uttarakhand", "India", "Regular", "05ADYPJ6278J1ZR", ""],
            [28, "Ashoka Marketing House", "Hanuman Nagar Bhogipura Shahganj, Agra", "Uttar Pradesh", "India", "Regular", "09AHNPD0709M1Z6", ""],
            [29, "Ashok Kumar & Brothers", "Kotwali Road,Mathura", "Uttar Pradesh", "India", "Regular", "09AAHFA5057C1ZO", ""],
            [30, "Asthvinayak Foods Private Limited", "2nd Floor Vinayak Tower,Sachin Tendulkar Marg, Sirol Road Chauraha,Morar Gwalior 474011", "Madhya Pradesh", "India", "Regular", "23AAXCA9365J1ZY", "AAXCA9365J"],
            [31, "Ayansh Trading", "SHOP NO. 04, ABDUL KADAR SIDDHIQUE, WARD, MANDI BAZAR, Burhanpur,, Burhanpur, Madhya Pradesh, 450331", "Madhya Pradesh", "India", "Regular", "23BPDPT9181C1ZT", "BPDPT9181C"],
            [32, "Ayub Hussain Rasheed Hussain", "Near Bus Stand.Pakbara,, MORADABAD", "Uttar Pradesh", "India", "Regular", "09AAHPH1505J1ZW", ""],
            [33, "Baba Traders", "Deeg(Distt.Bharatpur)", "Rajasthan", "India", "Regular", "08AEJPD2076E1ZR", ""],
            [34, "Babulal Girraj Prasad", "SABALGARH(Distt.Morena)", "Madhya Pradesh", "India", "Regular", "23BFSPB7527M1Z2", ""],
            [35, "Babulal Jain and Sons", "Bada Bazar, Goverdhan", "Uttar Pradesh", "India", "Regular", "09ABFPJ3210M1ZQ", "ABFPJ3210M"],
            [36, "Babulal Pradeep Kumar, Khurja", "Khurja,, U.P.", "Uttar Pradesh", "India", "Regular", "09AFIPA8996C1Z6", ""],
            [37, "Babu Lal Sri Kishan", "Ganga Mandir, Bharat Pur", "Rajasthan", "India", "Regular", "08AEMPS5944R1ZB", ""],
            [38, "Balaji Kirana Store", "Shrinagar,Pachokhara., TUNDLA(Distt.Firozabad)", "Uttar Pradesh", "India", "Regular", "09HKQPS0265G1ZK", "HKQPS0265G"],
            [39, "Balkishan Das Sudhir Kumar,Khurja", "Mandi Daan Ganj, Khurja (UP)", "Uttar Pradesh", "India", "Regular", "09ACVPK6950A1ZB", ""],
            [40, "B.B. Foods Private Limited", "C-25, EPIP, Shastri Puram, Agra, Agra, Uttar, Pradesh, 282001", "Uttar Pradesh", "India", "Regular", "09AABCB7983M3ZX", "AABCB7983M"],
            [41, "B.D.M.Traders", "Badi(Distt.Dholpur)", "Rajasthan", "India", "Regular", "08AHOPM6122E1ZC", "AHOPM6122E"],
            [42, "Bella Chow", "65 New Raja Ki Mandi Colony, Agra", "Uttar Pradesh", "India", "Regular", "09AIDPA8081A1ZO", "AIDPA8081A"],
            [43, "Bhagwan Das Agarwal and Company", "49, Motiganj Agra-01", "Uttar Pradesh", "India", "Regular", "09ABJPA0819K1ZQ", "ABJPA0819K"],
            [44, "BHAGWAN TRADING COMPANY", "12-B, MANDI STHAL, MANDI STHAL,, BAREILLY, Bareilly,", "Uttar Pradesh", "India", "Regular", "09AEIPA2806C1Z3", "AEIPA2806C"],
            [45, "Bhagwati Flour Milling Pvt Ltd", "309 Century Market Premdarwaja, Kalupur, Ahmedabad, Mill:Opp.G.I.D.C Estate National Highway,SAIJ KALOL", "Gujarat", "India", "Regular", "24AAACB7721L1ZQ", "AAACB7721L"],
            [46, "BHOLE BABA MILK FOOD INDUSTRIES PRIVATE LIMITED", "G 50TO 57,F-58 TO 65 ,GI-158 TO167,J-168, TO 169 ,GROWTH CENTRE ,ODELA ROAD, RIICO Industrial Area,Dholpur, Dholpur ,Rajasthan,3", "Rajasthan", "India", "Regular", "08AACCB7111J1ZU", "AACCB7111J"],
            [47, "BIPINCHANDRA NATWARLAL ATTAWALA", "20 A, HATHIKHANA MARKET YARD,, FATEHPURA, FATEHPURA, Vadodara,", "Gujarat", "India", "Regular", "24AAGFB0234M1ZQ", ""],
            [48, "Brij Narayan Kuldeep Kumar Jalaun", "Jwala Ganj, Jalaun", "Uttar Pradesh", "India", "Regular", "09AIDPP4772D1Z5", "AIDPP4772D"],
            [49, "Bundl Technologies Pvt Ltd", "G Hotel Kamla Nagar, Agra", "Uttar Pradesh", "India", "Regular", "09AAFCB7707D1ZS", ""],
            [50, "Chand Mal Jain", "Sadar Bazar,, KEKRI(Distt.Ajmer)", "Rajasthan", "India", "Regular", "08ACNPA3818P1Z7", "ACNPA3818P"],
            [51, "Chaubeji & Sons", "B 2 Site B, Industrial Area, Sikandra, Agra -282007", "Uttar Pradesh", "India", "Regular", "09AACFC4380M1Z6", "AACFC4380M"],
            [52, "Chetan Traders", "Maib Bazar,Wazirganj Road., KUNWARGAOI", "Uttar Pradesh", "India", "Regular", "09ALPPG1457M1ZL", "ALPPG1457M"],
            [53, "Chhiddimal Srinath Das", "Gopinath Bazar, Vrindavan, Mathura (U.P.)", "Uttar Pradesh", "India", "Regular", "09AEEPA4795E2ZI", "AEEPA4795E"],
            [54, "Chhoti Lal Lakda", "Ramganj Anaj Mandi, Jaipur 302 003", "Rajasthan", "India", "Regular", "08AAAFC7363E1ZM", "AAAFC7363E"],
            [55, "Chhoti Lal Lakda Commission Agent", "F-7, Surajpol Anaj Mandi, Jaipur- 302 003", "Rajasthan", "India", "Regular", "08AARPB6517C1ZV", "AARPB6517C"],
            [56, "Choice Agros Pvt.Ltd", "13th Miles Stone,G.T.Road., ALIGARH", "Uttar Pradesh", "India", "Regular", "09AAACC5753F1ZQ", ""],
            [57, "Chunna Lal & Sons", "6, Old Galla Mandi, Near Shiv Mandir, Firozabad", "Uttar Pradesh", "India", "Regular", "09AANFC1256F1ZH", "AANFC1256F"],
            [58, "Colva Foods Private Limited", "J-144,K=-96/97,Industrrial Area.Site-B., MATHURA", "Uttar Pradesh", "India", "Regular", "09AAJCC1302K1ZT", "AAJCC1302K"],
            [59, "C.R.Traders", "John*s Mill Compound,Jeoni Mandi,, AGRA", "Uttar Pradesh", "India", "Regular", "09BEPPG2943N1ZW", "BEPPG2943N"],
            [60, "Daulat & Company", "Khanda Medical Hall, Choti Chopar,, Jaipur- 302 002", "Rajasthan", "India", "Regular", "08AABFD1758K1ZC", "AABFD1758K"],
        ]

        # Map registration type from display name to model value
        registration_type_map = {
            'Regular': 'REGULAR',
            'Unregistered/Consumer': 'UNREGISTERED_CONSUMER',
            'e-Commerce Operator': 'ECOMMERCE_OPERATOR',
        }

        created_count = 0
        skipped_count = 0
        error_count = 0

        for party_data in parties_data:
            try:
                # Extract data: [Number, Particulars, Address, State, Country, Registration Type, GSTIN/UIN, PAN/IT No]
                _, particulars, address, state, country, reg_type_display, gstin_uin, pan_it_no = party_data
                
                # Skip if particulars is empty
                if not particulars or not particulars.strip():
                    skipped_count += 1
                    continue
                
                # Map registration type
                registration_type = registration_type_map.get(reg_type_display, 'REGULAR')
                
                # Handle empty strings for optional fields
                gstin_uin = gstin_uin.strip() if gstin_uin else None
                pan_it_no = pan_it_no.strip() if pan_it_no else None
                
                # Handle state and country - skip if "Not Applicable"
                if state == "Not Applicable" or not state or not state.strip():
                    state = "Not Applicable"
                if country == "Not Applicable" or not country or not country.strip():
                    country = "India"  # Default to India
                
                # Check if party with same GSTIN already exists (if GSTIN provided)
                if gstin_uin:
                    existing_party = Party.objects.filter(gstin_uin=gstin_uin).first()
                    if existing_party:
                        self.stdout.write(
                            self.style.WARNING(f'Skipping {particulars} - GSTIN {gstin_uin} already exists')
                        )
                        skipped_count += 1
                        continue
                
                # Create party
                party = Party.objects.create(
                    particulars=particulars.strip(),
                    address=address.strip() if address else '',
                    state=state,
                    country=country,
                    registration_type=registration_type,
                    gstin_uin=gstin_uin,
                    pan_it_no=pan_it_no,
                )
                
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created: {particulars}')
                )
                
            except Exception as e:
                error_count += 1
                self.stdout.write(
                    self.style.ERROR(f'Error creating party {party_data[1] if len(party_data) > 1 else "Unknown"}: {str(e)}')
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'\nImport complete!\n'
                f'Created: {created_count}\n'
                f'Skipped: {skipped_count}\n'
                f'Errors: {error_count}'
            )
        )

