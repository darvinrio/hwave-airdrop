# YT Overflow

## Reason

### TLDR:
Missing expiry date component in YT points calculation. 

### Details:
* The affected position is Pendle YT-hwHLP, Expiry on 25th Sep 2025.
* Since the points logic wasn't using expiry date, the points were calculated based on the total amount of YT-hwHLP held in wallet
* This meant, instead of zeroing down post 25th Sep 2025, the points were being distributed. 
* Given S2 was between 28th Aug - 21st Nov, this meant around 67% of the points were wrongly distributed.

### Fix:
* Intermediate Fix: Points from the position post Sep 25 are ignored on the MV that powers the endpoint thats powering the data. 
    * (This change is currently live on staging)
* Long term fix: Update processors to use expiry date


## Suggested Course of Remedy:
* The points were not supposed to be distributed to the users.
* Of the 516 affected reductions, 410 addresses (79%) had their allocation reduced by 50 to 70%, which implies, majority of their points were from the wrong distribution.
* Of the 9791 affected increases, 9765 addresses (99%) had their allocation increased by 20 to 25%, which is a significant boost for real users post Sep 25.

Hence would recommend adjust allocation to the new data.

## New Roots:
* S1 Root : `0xa609e5161f4a7a0f616710593d0010106aacd1971eb81acd5a194691899d664d`
* S2 Root : `0x7b4e3cc47350dd27519e2a4ac514519e89213cdd09995ee9e9180dd73c040049`
* Overall Root : `0x46bb6eb94942c0248e6c45f1ce331e030587958083bc4935d6ff1d3499ceebf2`

## Analytics 

### Point Diffs
| defi_wave_diff | bonus_wave_diff | defi_wave_diff_fmt_number | bonus_wave_diff_fmt_number |
|---|---|---|---|
| -3095767101.704739 | -683358528.403089 | -3.0958B | -683.3585M |

### Allocation Diffs:
![png](analysis/yt_overflow/image.png)

#### Affected Addresses Summary:
* Addresses with reduced allocation -> `516`
* Addresses with increased allocation -> `9791`
* Of reduced allocation addresses -> `410` (79%) have their allocation reduced by 50 to 70%
* Of increased allocation addresses -> `9765` (99%) have their allocation boosted by 20 to 25%

#### Top 10 addresses with increased allocation:
| wallet_address | total_hwave_wei_diff | total_hwave_wei_diff_fmt |
|---|---|---|
| 0xaF7FD67AE6B3E25F83291D5600fB… | 386554710517649171074891 | 386.5547k |
| 0x04CC5bE7baef93144c6A1f06846d… | 342516221135154287308190 | 342.5162k |
| 0x4352Cc849b33a936Ad93bB109aFD… | 327927213099141202402389 | 327.9272k |
| 0x08cf8Fca4ABe410758c937F23f4A… | 221412405195504868420238 | 221.4124k |
| 0x15E7e224DCfa4dba59f342f01c70… | 218927805058058206347251 | 218.9278k |
| 0x8F25818ff64Be1abee91ABca70c3… | 195565324829658790654049 | 195.5653k |
| 0xaCe0a4C087f7f199328Fb1e38d8d… | 189331538281919916031566 | 189.3315k |
| 0x813A3005B071791B98292c74CC07… | 182725177414878450331774 | 182.7252k |
| 0xAc950A62244E37d1FF9e6578054c… | 163246619472464942100822 | 163.2466k |
| 0x68e7E72938db36a5CBbCa7b52c71… | 150427307342771738859248 | 150.4273k |

### Top 10 decreases in reduced allocation:
| wallet_address | total_hwave_wei_diff | total_hwave_wei_diff_fmt |
|---|---|---|
| 0xCba2e96C5eDE34561458A1ceFcd5… | -1269119610452764997320943 | -1.2691M |
| 0xC34aE1A39662415a4720d4A3e7C2… | -1226725967711709903451343 | -1.2267M |
| 0x67a8624706f698c0b198321d86C5… | -1177615821879468374222821 | -1.1776M |
| 0x92eaaf32C0008DbA1b228cd622F0… | -946249202552680549189085 | -946.2492k |
| 0x23DE3C63d87A4b06f2B6fE38A39d… | -707280541840822192849692 | -707.2805k |
| 0xaCCbe4A95776c87b7Ec8249bAc85… | -607757244288681966209918 | -607.7572k |
| 0xC328dFcD2C8450e2487a91daa9B7… | -519949548925561798106463 | -519.9495k |
| 0xD1Abe5DB14d073883f2084c2aF10… | -496945616963036423406281 | -496.9456k |
| 0xbA55BDbF959DF826dA6c35487eB1… | -437681999450335908475954 | -437.682k |
| 0x1201C161b61BE0c5162d4f3De0A5… | -431908713449563001210694 | -431.9087k |

## More 

* new entry on refersh - 0x9c919bd5222dA7E44AD276D3E98aC2c961845Ac3,CODE11,0xB55307168322EcC6789ceB568599816d2a148a93,337005065.5199106