# Fork extractor domains

yt-dlpp bundles 45 extractor classes in 34 modules. The table lists 109 domains, including alternate hosts. Each extractor targets individual video or scene URLs. The fork also repairs the inherited `DrTuberIE` for `drtuber.com` and adds `drtvid.com` links. [Upstream site list](supportedsites.md) · [DrTuber extractor](yt_dlp/extractor/drtuber.py)

Scope describes the media available to the extractor on the public page. Trailer and preview entries refer to the public version of the scene. A URL returned by `-g` may expire or require the page's Referer. To see the headers associated with the selected format, use `--print http_headers`.

| Domains | Scope | Extractor and module |
| --- | --- | --- |
| `abxxx.com`, `abxxx.tube` | Public video player, including redirect host | `AbXXXIE` · [abxxx.py](yt_dlp/extractor/fork_adapters/abxxx.py) |
| `amateureuro.com` | Public trailer | `AmateurEuroIE` · [amateureuro.py](yt_dlp/extractor/fork_adapters/amateureuro.py) |
| `anal.media` | Public video player | `AnalMediaIE` · [analmedia.py](yt_dlp/extractor/fork_adapters/analmedia.py) |
| `around.xxx` | Public video files from its own server and listed network tubes | `AroundIE` · [around.py](yt_dlp/extractor/fork_adapters/around.py) |
| `gaymensextube.com`, `gaystubes.tv`, `gaytubes.tv`, `igaysex.tv` | Public scene HLS | `AstroVideoIE` · [astrovideo.py](yt_dlp/extractor/fork_adapters/astrovideo.py) |
| `bangbros.com` | Public scene player | `BangBrosIE` · [bangbros.py](yt_dlp/extractor/fork_adapters/bangbros.py) |
| `bdsmx.tube`, `bdsmx-porn.com`, `vid-bx.com` | Public MP4 preview | `BDSMXIE` · [publicpreview.py](yt_dlp/extractor/fork_adapters/publicpreview.py) |
| `blackmyholes.com` | Public HLS trailer | `BlackMyHolesIE` · [blackmyholes.py](yt_dlp/extractor/fork_adapters/blackmyholes.py) |
| `fakings.com`, `pepeporn.com` | Public trailer metadata | `FakingsIE` · [fakings.py](yt_dlp/extractor/fork_adapters/fakings.py) |
| `faphouse.com`, `fhgte.com` | Public trailer, including redirect host | `FapHouseIE` · [faphouse.py](yt_dlp/extractor/fork_adapters/faphouse.py) |
| `fetishpapa.com` | Public video player | `FetishPapaIE` · [fetishpapa.py](yt_dlp/extractor/fork_adapters/fetishpapa.py) |
| `black4k.com`, `daddy4k.com`, `mature4k.com`, `old4k.com`, `rim4k.com`, `shame4k.com`, `tutor4k.com`, `vip4k.com` | Public trailer | `FourKTrailerIE` · [fourk.py](yt_dlp/extractor/fork_adapters/fourk.py) |
| `hd21.com`, `h21vid.com` | Public video player, including redirect host | `HD21IE` · [proporn.py](yt_dlp/extractor/fork_adapters/proporn.py) |
| `homo.xxx` | Public video player | `HomoXXXIE` · [homoxxx.py](yt_dlp/extractor/fork_adapters/homoxxx.py) |
| `iceporn.com`, `icpvid.com` | Public video player, including redirect host | `IcePornIE` · [proporn.py](yt_dlp/extractor/fork_adapters/proporn.py) |
| `juicyvid.com` | Public video player | `JuicyVidIE` · [kvsplayer.py](yt_dlp/extractor/fork_adapters/kvsplayer.py) |
| `letsporn.com` | Public video player, including language subdomains | `LetsPornIE` · [kvsplayer.py](yt_dlp/extractor/fork_adapters/kvsplayer.py) |
| `lifeselector.com` | Public game trailer | `LifeSelectorIE` · [lifeselector.py](yt_dlp/extractor/fork_adapters/lifeselector.py) |
| `loyalfans.com` | Public video-store trailer, where the site does not require age verification | `LoyalFansIE` · [loyalfans.py](yt_dlp/extractor/fork_adapters/loyalfans.py) |
| `milffox.com` | Public video player | `MilfFoxIE` · [milffox.py](yt_dlp/extractor/fork_adapters/milffox.py) |
| `johnnyrapid.com`, `missmalorieswitch.com`, `rickysroom.com`, `upskirtjerk.com`, `wankitnow.com` | Public trailer, including supported tracked scene routes | `NextTrailersIE` · [nexttrailers.py](yt_dlp/extractor/fork_adapters/nexttrailers.py) |
| `pornlib.com`, `prlvid.com` | Public video player, including redirect host | `PornLibIE` · [proporn.py](yt_dlp/extractor/fork_adapters/proporn.py) |
| `porner.tv` | Public video player | `PornerTVIE` · [pornertv.py](yt_dlp/extractor/fork_adapters/pornertv.py) |
| `pornoxo.com`, `pxohub.com` | Public HLS player on current `/videos/` URLs | `PornoXOPlayerIE` · [pornoxoplayer.py](yt_dlp/extractor/fork_adapters/pornoxoplayer.py) |
| `proporn.club`, `prpvid.com` | Public video player, including redirect host | `ProPornIE` · [proporn.py](yt_dlp/extractor/fork_adapters/proporn.py) |
| `babestare.com`, `manupfilms.com`, `submissed.com`, `sweetfemdom.com` | Public clip | `PublicClipIE` · [publicclip.py](yt_dlp/extractor/fork_adapters/publicclip.py) |
| `hentaied.com`, `parasited.com` | Public guest preview | `PublicGuestPreviewIE` · [publicscene.py](yt_dlp/extractor/fork_adapters/publicscene.py) |
| `cosplayporntube.com`, `cremz.com`, `firstclasspov.com`, `hotwifexxx.com`, `mrluckypov.com`, `mrluckyraw.com`, `mrluckyvip.com`, `penthousegold.com`, `private.com`, `rawattack.com`, `spizoo.com`, `vipissy.com` | Primary public scene player or trailer, depending on the site | `PublicScenePlayerIE` · [publicscene.py](yt_dlp/extractor/fork_adapters/publicscene.py) |
| `18tokyo.com`, `bigtitstokyo.com`, `japanesematures.com`, `jpmilfs.com`, `povjp.com`, `wierdjapan.com` | Public video metadata | `PublicVideoObjectIE` · [publicscene.py](yt_dlp/extractor/fork_adapters/publicscene.py) |
| `itsrealamateurs.com`, `stiefmutter.com` | Public MP4 and HLS on `/watch/` pages | `PublicWatchIE` · [publicwatch.py](yt_dlp/extractor/fork_adapters/publicwatch.py) |
| `reflectivedesire.com` | Public teaser | `ReflectiveDesireIE` · [reflectivedesire.py](yt_dlp/extractor/fork_adapters/reflectivedesire.py) |
| `sharesome.com` | Public video or preview for a post | `ShareSomeIE` · [sharesome.py](yt_dlp/extractor/fork_adapters/sharesome.py) |
| `shemalestube.com` | Public video player | `ShemalesTubeIE` · [shemalestube.py](yt_dlp/extractor/fork_adapters/shemalestube.py) |
| `starwank.com` | Public video player | `StarWankIE` · [starwank.py](yt_dlp/extractor/fork_adapters/starwank.py) |
| `thexxxtherapist.com` | Public trailer | `TheXXXTherapistIE` · [thexxxtherapist.py](yt_dlp/extractor/fork_adapters/thexxxtherapist.py) |
| `tubeon.com`, `tbnvid.com` | Public video player, including redirect host | `TubeOnIE` · [proporn.py](yt_dlp/extractor/fork_adapters/proporn.py) |
| `hdtube.porn`, `rat.xxx`, `sexvid.xxx`, `svideos.xxx`, `zbgalleries.com`, `zbporn.com` | Public video player, including alternate hosts | `TubePartnershipIE` · [tubepartnership.py](yt_dlp/extractor/fork_adapters/tubepartnership.py) |
| `12milf.com` | Public video player, including tracked `video-click.php` links | `TwelveMilfIE` · [cleantubeplayer.py](yt_dlp/extractor/fork_adapters/cleantubeplayer.py) |
| `twistys.com` | Public scene preview | `TwistysIE` · [twistys.py](yt_dlp/extractor/fork_adapters/twistys.py) |
| `viptube.com`, `vptvid.com` | Public video player, including redirect host | `VipTubeIE` · [proporn.py](yt_dlp/extractor/fork_adapters/proporn.py) |
| `vivatube.com`, `vvtvid.com` | Public video player, including redirect host | `VivaTubeIE` · [proporn.py](yt_dlp/extractor/fork_adapters/proporn.py) |
| `bigassz.com`, `bondagevidz.com`, `ebvids.com`, `hard3r.com`, `japflaps.com`, `lustles.com`, `maturekinkys.com`, `pornfant.com`, `povpoof.com`, `public-porno.com` | Public video player | `W4nkrIE` · [w4nkr.py](yt_dlp/extractor/fork_adapters/w4nkr.py) |
| `watch4beauty.com` | Public issue preview | `Watch4BeautyIE` · [watch4beauty.py](yt_dlp/extractor/fork_adapters/watch4beauty.py) |
| `winporn.com`, `wnvid.com` | Public video player, including redirect host | `WinPornIE` · [proporn.py](yt_dlp/extractor/fork_adapters/proporn.py) |
| `xmilf.com`, `vid-xm.com` | Public MP4 preview | `XMilfIE` · [publicpreview.py](yt_dlp/extractor/fork_adapters/publicpreview.py) |

Many entries also match their `www` host. `NextTrailersIE` accepts numbered `www` hosts for JohnnyRapid and WankItNow and `register` hosts for MissMalorieSwitch, RickysRoom and UpskirtJerk. `TheXXXTherapistIE` also accepts numbered `www` hosts.
