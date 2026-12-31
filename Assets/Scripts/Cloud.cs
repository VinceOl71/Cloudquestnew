using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Serialization;

namespace CloudQuest
{
    /// <summary>
    /// One cloud, sitting on a cloud spot. It delivers its type's ability
    /// (platform, bridge, higher jump, rain, lift) and animates every change,
    /// so the learner always sees what a click did.
    ///
    /// The cloud is split in two. The root holds the still collider the player
    /// stands on; the Art child does all the moving. The art can bob, squash
    /// and pop freely without shaking the player off. The collider only moves
    /// when the cloud really changes shape, and then it carries the player
    /// with it.
    ///
    /// Every animation is driven from code and every size is fixed here, so the
    /// art can be swapped without redoing either. Tools/LevelBuilder/clouds.py
    /// makes the current art from the same pack as the terrain.
    /// </summary>
    public class Cloud : MonoBehaviour
    {
        private enum Phase
        {
            Idle,
            Forming,   // popping into existence on an empty spot
            Morphing,  // shrinking away before turning into another type
            Growing,   // a cumulus building up into a cumulonimbus
            Shrinking, // a cumulonimbus settling back into a cumulus
            Leaving    // evaporating after a right-click
        }

        private struct Pose
        {
            public Sprite Sprite;
            public Vector2 Size;   // unscaled art size, world units
            public Vector2 Drawn;  // size the renderer draws before scaling
            public bool Repeats;   // the picture's middle repeats instead of stretching
            public Vector2 Scale;
            public Vector2 Offset; // art centre, relative to the cloud root
            public bool Solid;
            public Rect Deck;      // the standable part, relative to the cloud root
        }

        [Header("Rain")]
        [Tooltip("How far below the cloud its rain can reach, in world units.")]
        [SerializeField] private float rainReach = 12f;

        [Tooltip("Layers a cloud may rain on.")]
        [SerializeField] private LayerMask rainMask = ~0;

        [Tooltip("Surfaces the falling drops stop and splash on: Ground, Water and Wall, so rain visibly hits a rock. Only the look of the rain; water still collects below.")]
        [SerializeField] private LayerMask rainLandsOn = (1 << 3) | (1 << 4) | (1 << 6);

        [Header("Artwork")]
        [Tooltip("Renderer that shows the cloud, on a child so it can animate while the collider stays still.")]
        [SerializeField] private SpriteRenderer art;
        [Tooltip("Leave any of these empty to use a generated placeholder shape for that type.")]
        [SerializeField] private Sprite cirrusArt;
        [SerializeField] private Sprite cumulusArt;
        [SerializeField] private Sprite stratusArt;
        [FormerlySerializedAs("nimbostratusArt")]
        [SerializeField] private Sprite nimbusArt;
        [SerializeField] private Sprite cumulonimbusArt;

        [Header("Animation timing (seconds)")]
        [Tooltip("A new cloud popping into shape.")]
        [SerializeField] private float formSeconds = 0.45f;

        [Tooltip("A stratus unrolling across its spot.")]
        [SerializeField] private float unrollSeconds = 0.6f;

        [Tooltip("A cloud shrinking away before it becomes another type.")]
        [SerializeField] private float morphSeconds = 0.18f;

        [Tooltip("A cumulus building up into a cumulonimbus.")]
        [SerializeField] private float growSeconds = 1.6f;

        [Tooltip("A removed cloud evaporating.")]
        [SerializeField] private float leaveSeconds = 0.45f;

        [Header("Animation feel")]
        [Tooltip("How far a cloud bobs up and down while it waits, in world units.")]
        [SerializeField] private float bobHeight = 0.06f;

        [Tooltip("How much a cloud squashes when the player lands on it.")]
        [SerializeField] private float landingSquash = 0.14f;

        [Tooltip("How much a cirrus flexes when it launches the player.")]
        [SerializeField] private float launchPulse = 0.18f;

        private const float DeckRounding = 0.05f;

        private BoxCollider2D deck;
        private SpriteRenderer fadingArt;
        private SpriteParticles fxFront;
        private SpriteParticles fxBack;

        private Phase phase = Phase.Idle;
        private float phaseStart;
        private CloudType nextType;

        // how long the picture of a forming cloud waits for the mist that makes it
        private float mistDelay;
        private bool burstWaiting;

        private float spotWidth;
        private bool rainFalls = true;
        private bool destroyed;

        private bool deckApplied;
        private Rect appliedDeck;
        private bool ghost;
        private readonly List<Rigidbody2D> carried = new List<Rigidbody2D>();

        private float seed;
        private float squashStart = -10f;
        private float squashStrength;
        private float launchStart = -10f;
        private float shakeUntil = -10f;
        private float flickerUntil = -10f;
        private float nextFlicker;
        private float rainBudget;
        private float growPuffBudget;

        public CloudType Type { get; private set; }

        /// <summary>The spot this cloud sits on.</summary>
        public CloudSpot Spot { get; private set; }

        /// <summary>True while an animation that changes the cloud is still playing.</summary>
        public bool Busy { get { return phase != Phase.Idle; } }

        public bool IsLeaving { get { return phase == Phase.Leaving; } }

        /// <summary>Jump speed multiplier for a jump made from this cloud.</summary>
        public float JumpBoost
        {
            get
            {
                if (phase == Phase.Leaving || ghost || !deckApplied)
                {
                    return 1f;
                }

                return CloudScience.JumpBoost(Type);
            }
        }

        /// <summary>Where the cloud is drawn right now, for clicking on it.</summary>
        public Bounds ArtBounds
        {
            get { return art != null ? art.bounds : new Bounds(transform.position, Vector3.one); }
        }

        /// <summary>Where a type of cloud ends up on this spot once it is finished, for effects to aim at.</summary>
        public Bounds FinishedShape(CloudType type)
        {
            Pose pose = RestPose(type);
            return new Bounds(transform.position + (Vector3)pose.Offset,
                              new Vector3(pose.Size.x * pose.Scale.x, pose.Size.y * pose.Scale.y, 1f));
        }

        /// <summary>Order the cloud is drawn in, so effects can go behind it.</summary>
        public int DrawOrder { get { return art != null ? art.sortingOrder : 0; } }

        /// <summary>Material the cloud is drawn with, so spots and effects can match it.</summary>
        public Material ArtMaterial
        {
            get
            {
                if (art != null)
                {
                    return art.sharedMaterial;
                }

                SpriteRenderer rootRenderer = GetComponent<SpriteRenderer>();
                return rootRenderer != null ? rootRenderer.sharedMaterial : null;
            }
        }

        // ------------------------------------------------------------------
        // Commands
        // ------------------------------------------------------------------

        /// <summary>Brings the cloud into being on a spot, with its forming animation.</summary>
        public void Form(CloudType type, CloudSpot spot, bool rainOn)
        {
            Form(type, spot, rainOn, true);
        }

        /// <summary>
        /// Puts the cloud on a spot. With <paramref name="animate"/> false it
        /// is simply there, settled, as a cloud the level opens with should be.
        /// </summary>
        public void Form(CloudType type, CloudSpot spot, bool rainOn, bool animate)
        {
            Form(type, spot, rainOn, animate, 0f);
        }

        /// <summary>
        /// As above, with the picture held back <paramref name="waitForMist"/>
        /// seconds while bent mist flies to the spot. The cloud can still be
        /// stood on straight away, and is finished at the same moment.
        /// </summary>
        public void Form(CloudType type, CloudSpot spot, bool rainOn, bool animate, float waitForMist)
        {
            EnsureParts();
            Spot = spot;
            spotWidth = spot != null ? spot.Width : 0f;
            rainFalls = rainOn;

            SetType(type);
            if (animate)
            {
                Begin(Phase.Forming);
                mistDelay = Mathf.Min(waitForMist, FormDuration() * 0.5f);
                burstWaiting = true;
            }
            else
            {
                Begin(Phase.Idle);
            }
        }

        /// <summary>
        /// Starts turning this cloud into another type. A cumulus grows into a
        /// cumulonimbus; a cumulonimbus first settles back into a cumulus;
        /// anything else shrinks away and pops back as the new type.
        /// </summary>
        public bool ChangeTo(CloudType target)
        {
            if (Busy || target == Type)
            {
                return false;
            }

            if (Type == CloudType.Cumulus && target == CloudType.Cumulonimbus)
            {
                ShowFadingArt();
                SetType(CloudType.Cumulonimbus);
                Begin(Phase.Growing);
                growPuffBudget = 0f;
                return true;
            }

            nextType = target;

            if (Type == CloudType.Cumulonimbus)
            {
                Begin(Phase.Shrinking);
                return true;
            }

            Begin(Phase.Morphing);
            PuffBurst(6, 0.7f);
            return true;
        }

        /// <summary>Evaporates the cloud and removes it. Anyone standing on it drops.</summary>
        public void Dissolve()
        {
            if (phase == Phase.Leaving)
            {
                return;
            }

            Begin(Phase.Leaving);

            if (deck != null)
            {
                deck.enabled = false;
            }

            deckApplied = false;
            HideFadingArt();
            PuffBurst(14, 1.3f);
        }

        /// <summary>A quick shake that says "no", for a change that is not allowed.</summary>
        public void Reject()
        {
            shakeUntil = Time.time + 0.3f;
        }

        /// <summary>Called by the player when they jump off this cloud.</summary>
        public void JumpedFrom(Vector2 feet)
        {
            if (Type != CloudType.Cirrus || !deckApplied)
            {
                return;
            }

            launchStart = Time.time;

            float top = transform.position.y + appliedDeck.yMax;
            Color spark = new Color(0.75f, 0.9f, 1f, 0.95f);
            for (int i = 0; i < 10; i++)
            {
                Vector2 from = new Vector2(feet.x + Random.Range(-0.4f, 0.4f), top + Random.Range(-0.05f, 0.1f));
                Vector2 velocity = new Vector2(Random.Range(-0.7f, 0.7f), Random.Range(5f, 8.5f));
                fxFront.Spark(from, velocity, Random.Range(0.3f, 0.45f), 0.06f, 0.5f, spark);
            }

            fxFront.Puff(new Vector2(feet.x, top), Vector2.zero, 0.3f, 0.3f, 1.6f, new Color(0.7f, 0.88f, 1f, 0.55f));
        }

        // ------------------------------------------------------------------
        // Unity
        // ------------------------------------------------------------------

        private void Awake()
        {
            EnsureParts();
            seed = Random.value * 10f;
            nextFlicker = Time.time + Random.Range(1.2f, 2.8f);
        }

        private void OnDestroy()
        {
            if (Spot != null && Spot.Occupant == this)
            {
                Spot.Occupant = null;
            }
        }

        private void FixedUpdate()
        {
            float now = Time.time;
            Advance(now);
            if (destroyed)
            {
                return;
            }

            SyncDeck(CurrentPose(now));
            Rain();
        }

        private void Update()
        {
            float now = Time.time;
            Advance(now);
            if (destroyed)
            {
                return;
            }

            Pose pose = CurrentPose(now);
            Animate(pose, now);
            RainVisuals();
            GrowthVisuals(now);
        }

        private void OnCollisionEnter2D(Collision2D collision)
        {
            if (phase == Phase.Leaving || !deckApplied || collision.rigidbody == null)
            {
                return;
            }

            // Only a landing from above squashes the cloud, not a bump from the side
            float top = transform.position.y + appliedDeck.yMax;
            if (collision.collider.bounds.min.y < top - 0.1f)
            {
                return;
            }

            float impact = Mathf.Abs(collision.relativeVelocity.y);
            if (impact < 1f)
            {
                return;
            }

            squashStart = Time.time;
            squashStrength = landingSquash * Mathf.Clamp(impact / 12f, 0.35f, 1f);

            // a little cloud kicked up from under the feet
            Vector2 feet = new Vector2(collision.collider.bounds.center.x, top);
            Color puff = PuffColour(0.6f);
            fxFront.CloudPuff(feet + new Vector2(-0.2f, 0.05f), new Vector2(-0.8f, 0.3f), 0.35f, 0.25f, 0.5f, puff);
            fxFront.CloudPuff(feet + new Vector2(0.2f, 0.05f), new Vector2(0.8f, 0.3f), 0.35f, 0.25f, 0.5f, puff);
        }

        // ------------------------------------------------------------------
        // Set-up
        // ------------------------------------------------------------------

        private void EnsureParts()
        {
            if (art == null)
            {
                // An older prefab kept the renderer on the root. Give the look
                // its own child so the root's collider can stay still.
                SpriteRenderer rootRenderer = GetComponent<SpriteRenderer>();
                GameObject child = new GameObject("Art");
                child.transform.SetParent(transform, false);
                art = child.AddComponent<SpriteRenderer>();
                if (rootRenderer != null)
                {
                    art.sharedMaterial = rootRenderer.sharedMaterial;
                    art.sortingLayerID = rootRenderer.sortingLayerID;
                    art.sortingOrder = rootRenderer.sortingOrder;
                    rootRenderer.enabled = false;
                }
            }

            if (deck == null)
            {
                deck = GetComponent<BoxCollider2D>();
                if (deck == null)
                {
                    deck = gameObject.AddComponent<BoxCollider2D>();
                }

                deck.enabled = false;
            }

            // The player only counts as standing on things in the Ground layer
            if (gameObject.layer == 0)
            {
                int ground = LayerMask.NameToLayer("Ground");
                if (ground >= 0)
                {
                    gameObject.layer = ground;
                }
            }

            if (fxFront == null)
            {
                fxFront = SpriteParticles.Create("Fx Front", transform, art, 1);
            }

            if (fxBack == null)
            {
                fxBack = SpriteParticles.Create("Fx Back", transform, art, -1);
            }
        }

        private void SetType(CloudType type)
        {
            Type = type;
            name = "Cloud (" + CloudScience.DisplayName(type) + ")";
        }

        private void Begin(Phase next)
        {
            phase = next;
            phaseStart = Time.time;
        }

        private float Elapsed(float now)
        {
            return now - phaseStart;
        }

        private float FormDuration()
        {
            return Type == CloudType.Stratus ? unrollSeconds : formSeconds;
        }

        private float ShrinkDuration()
        {
            return growSeconds * 0.6f;
        }

        /// <summary>
        /// Moves on to the next phase once the current one has run its time.
        /// Called from both Update and FixedUpdate, and safe to call twice.
        /// </summary>
        private void Advance(float now)
        {
            switch (phase)
            {
                case Phase.Forming:
                    if (burstWaiting && Elapsed(now) >= mistDelay)
                    {
                        burstWaiting = false;
                        PuffBurst(10, 1f);
                    }

                    if (Elapsed(now) >= FormDuration())
                    {
                        phase = Phase.Idle;
                    }
                    break;

                case Phase.Morphing:
                    if (Elapsed(now) >= morphSeconds)
                    {
                        SetType(nextType);
                        Begin(Phase.Forming);
                        mistDelay = 0f;
                        PuffBurst(8, 0.9f);
                    }
                    break;

                case Phase.Growing:
                    if (Elapsed(now) >= growSeconds)
                    {
                        phase = Phase.Idle;
                        HideFadingArt();
                    }
                    break;

                case Phase.Shrinking:
                    if (Elapsed(now) >= ShrinkDuration())
                    {
                        SetType(CloudType.Cumulus);
                        if (nextType != CloudType.Cumulus)
                        {
                            Begin(Phase.Morphing);
                        }
                        else
                        {
                            phase = Phase.Idle;
                        }
                    }
                    break;

                case Phase.Leaving:
                    if (Elapsed(now) >= leaveSeconds && !destroyed)
                    {
                        destroyed = true;
                        fxFront.ReleaseWhenDone();
                        fxBack.ReleaseWhenDone();
                        Destroy(gameObject);
                    }
                    break;
            }
        }

        // ------------------------------------------------------------------
        // Shape
        // ------------------------------------------------------------------

        private Sprite SpriteFor(CloudType type)
        {
            switch (type)
            {
                case CloudType.Cirrus:       return cirrusArt;
                case CloudType.Cumulus:      return cumulusArt;
                case CloudType.Stratus:      return stratusArt;
                case CloudType.Nimbus:       return nimbusArt;
                case CloudType.Cumulonimbus: return cumulonimbusArt;
                default:                     return null;
            }
        }

        /// <summary>
        /// Size of each type of cloud. Fixed here rather than read from the
        /// picture, so new art never moves the deck or the rain: a picture is
        /// fitted to this size, whatever its own.
        /// </summary>
        private static Vector2 SizeOf(CloudType type)
        {
            switch (type)
            {
                case CloudType.Cirrus:       return new Vector2(3.2f, 0.96f);
                case CloudType.Cumulus:      return new Vector2(2.56f, 1.76f);
                case CloudType.Stratus:      return new Vector2(4.2f, 0.84f);
                case CloudType.Nimbus:       return new Vector2(3.84f, 1.8f);
                case CloudType.Cumulonimbus: return new Vector2(3.0f, 3.84f);
                default:                     return Vector2.one;
            }
        }

        /// <summary>Tint for the placeholder shape, so each type still reads at a glance.</summary>
        private static Color PlaceholderTint(CloudType type)
        {
            switch (type)
            {
                case CloudType.Cirrus:       return new Color(0.88f, 0.95f, 1.00f, 0.85f);
                case CloudType.Cumulus:      return new Color(1.00f, 1.00f, 1.00f, 1f);
                case CloudType.Stratus:      return new Color(0.80f, 0.83f, 0.88f, 1f);
                case CloudType.Nimbus:       return new Color(0.50f, 0.54f, 0.60f, 1f);
                case CloudType.Cumulonimbus: return new Color(0.40f, 0.43f, 0.52f, 1f);
                default:                     return Color.white;
            }
        }

        /// <summary>
        /// The standable part of each art shape. x is its width as a share of
        /// the art's width; y how far it sits below the art's top, as a share of
        /// the height; z its thickness, as a share of the height. Standing
        /// slightly into the top of the cloud is what makes it look soft.
        /// </summary>
        private static Vector3 DeckShape(CloudType type)
        {
            switch (type)
            {
                case CloudType.Cumulus:      return new Vector3(0.82f, 0.28f, 0.51f);
                case CloudType.Stratus:      return new Vector3(0.95f, 0.36f, 0.42f);
                case CloudType.Cirrus:       return new Vector3(0.875f, 0.40f, 0.21f);
                case CloudType.Cumulonimbus: return new Vector3(0.80f, 0.065f, 0.857f);
                default:                     return Vector3.zero;
            }
        }

        /// <summary>Local height of the cumulus's base, which a cumulonimbus grows up from.</summary>
        private float Baseline()
        {
            return -SizeOf(CloudType.Cumulus).y * 0.5f;
        }

        private Pose RestPose(CloudType type)
        {
            Pose pose = new Pose();
            Sprite sprite = SpriteFor(type);
            pose.Sprite = sprite != null ? sprite : CloudFx.PlaceholderCloud;
            pose.Size = SizeOf(type);
            pose.Drawn = pose.Sprite.bounds.size;
            pose.Scale = Vector2.one;
            pose.Offset = Vector2.zero;
            pose.Solid = CloudScience.IsSolid(type);

            if (type == CloudType.Stratus && spotWidth > 0f)
            {
                // A stratus is a bridge across the whole spot
                float deckWidth = pose.Size.x * DeckShape(type).x;
                pose.Scale.x = Mathf.Max(0.4f, spotWidth / deckWidth);
            }

            // A picture with left and right borders keeps its ends and repeats
            // its middle, so a long bridge does not smear
            float ends = (pose.Sprite.border.x + pose.Sprite.border.z) / pose.Sprite.pixelsPerUnit;
            if (ends > 0f)
            {
                pose.Repeats = true;
                pose.Drawn.x = CloudSheet.Length(pose.Size.x * pose.Scale.x, ends, pose.Drawn.x - ends);
            }

            if (type == CloudType.Cumulonimbus)
            {
                // It grew out of a cumulus, so it keeps the cumulus's base
                pose.Offset.y = Baseline() + pose.Size.y * 0.5f;
            }

            pose.Deck = DeckOf(type, pose);
            return pose;
        }

        private static Rect DeckOf(CloudType type, Pose pose)
        {
            Vector3 shape = DeckShape(type);
            float width = pose.Size.x * pose.Scale.x * shape.x;
            float height = pose.Size.y * pose.Scale.y;
            float top = pose.Offset.y + height * (0.5f - shape.y);
            float thickness = height * shape.z;
            return new Rect(pose.Offset.x - width * 0.5f, top - thickness, width, thickness);
        }

        /// <summary>
        /// The cloud part way between a cumulus (0) and a cumulonimbus (1). The
        /// storm art starts squashed to the cumulus's size and stretches up
        /// from the same base, and the deck rises with its top.
        /// </summary>
        private Pose GrowPose(float t)
        {
            Pose from = RestPose(CloudType.Cumulus);
            Pose to = RestPose(CloudType.Cumulonimbus);

            Pose pose = to;
            Vector2 squashed = new Vector2(from.Size.x / to.Size.x, from.Size.y / to.Size.y);
            pose.Scale = Vector2.Lerp(squashed, Vector2.one, t);
            pose.Offset = new Vector2(0f, Baseline() + to.Size.y * pose.Scale.y * 0.5f);
            pose.Deck = new Rect(Mathf.Lerp(from.Deck.x, to.Deck.x, t),
                                 Mathf.Lerp(from.Deck.y, to.Deck.y, t),
                                 Mathf.Lerp(from.Deck.width, to.Deck.width, t),
                                 Mathf.Lerp(from.Deck.height, to.Deck.height, t));
            pose.Solid = true;
            return pose;
        }

        private Pose CurrentPose(float now)
        {
            switch (phase)
            {
                case Phase.Growing:
                    return GrowPose(CloudFx.InOutSine(Elapsed(now) / growSeconds));
                case Phase.Shrinking:
                    return GrowPose(1f - CloudFx.InOutSine(Elapsed(now) / ShrinkDuration()));
                default:
                    return RestPose(Type);
            }
        }

        // ------------------------------------------------------------------
        // Physics: the deck the player stands on
        // ------------------------------------------------------------------

        /// <summary>
        /// Keeps the collider matching the cloud's shape. When the top moves,
        /// anyone standing on it moves with it, which is what lets a growing
        /// cumulonimbus lift the player.
        /// </summary>
        private void SyncDeck(Pose pose)
        {
            bool wanted = pose.Solid && phase != Phase.Leaving;
            if (!wanted)
            {
                if (deckApplied)
                {
                    deck.enabled = false;
                    deckApplied = false;
                }

                return;
            }

            Rect target = pose.Deck;
            if (deckApplied && SameRect(target, appliedDeck))
            {
                if (ghost)
                {
                    TryClearGhost();
                }

                return;
            }

            if (deckApplied)
            {
                float rise = target.yMax - appliedDeck.yMax;
                if (Mathf.Abs(rise) > 0.0001f)
                {
                    CarryRiders(appliedDeck, target, rise);
                }
            }

            bool reshaping = deckApplied && (phase == Phase.Growing || phase == Phase.Shrinking);

            // Rounded corners let the player slide on and off a cloud where it
            // meets the ground, instead of catching on a hairline step
            deck.edgeRadius = DeckRounding;
            deck.size = new Vector2(Mathf.Max(0.01f, target.width - DeckRounding * 2f),
                                    Mathf.Max(0.01f, target.height - DeckRounding * 2f));
            deck.offset = target.center;
            deck.enabled = true;
            deckApplied = true;
            appliedDeck = target;

            // A storm cloud widening as it climbs just nudges anyone beside it;
            // turning it soft would drop whoever it is lifting
            if (reshaping)
            {
                return;
            }

            // A cloud that appears around the player stays soft until they are clear of it
            if (OverlapsBody(target))
            {
                ghost = true;
                deck.isTrigger = true;
            }
            else if (ghost)
            {
                TryClearGhost();
            }
        }

        private void CarryRiders(Rect from, Rect to, float rise)
        {
            float left = Mathf.Max(from.xMin, to.xMin);
            float right = Mathf.Min(from.xMax, to.xMax);
            if (right <= left)
            {
                return;
            }

            Vector2 origin = transform.position;
            float top = origin.y + from.yMax;
            Vector2 centre = new Vector2(origin.x + (left + right) * 0.5f, top + 0.1f);
            Vector2 size = new Vector2(right - left, 0.24f);

            carried.Clear();
            Collider2D[] hits = Physics2D.OverlapBoxAll(centre, size, 0f);
            for (int i = 0; i < hits.Length; i++)
            {
                Rigidbody2D body = hits[i].attachedRigidbody;
                if (body == null || body.bodyType != RigidbodyType2D.Dynamic || carried.Contains(body))
                {
                    continue;
                }

                // Only something resting on the top, not something passing its side
                if (hits[i].bounds.min.y < top - 0.08f)
                {
                    continue;
                }

                carried.Add(body);
                body.position += new Vector2(0f, rise);
                if (body.linearVelocity.y < 0f)
                {
                    body.linearVelocity = new Vector2(body.linearVelocity.x, 0f);
                }
            }
        }

        private bool OverlapsBody(Rect local)
        {
            Vector2 centre = (Vector2)transform.position + local.center;
            Vector2 size = new Vector2(Mathf.Max(0.01f, local.width - 0.06f), Mathf.Max(0.01f, local.height - 0.06f));

            Collider2D[] hits = Physics2D.OverlapBoxAll(centre, size, 0f);
            for (int i = 0; i < hits.Length; i++)
            {
                Rigidbody2D body = hits[i].attachedRigidbody;
                if (body != null && body.bodyType == RigidbodyType2D.Dynamic)
                {
                    return true;
                }
            }

            return false;
        }

        private void TryClearGhost()
        {
            if (!OverlapsBody(appliedDeck))
            {
                ghost = false;
                deck.isTrigger = false;
            }
        }

        private static bool SameRect(Rect a, Rect b)
        {
            const float e = 0.0005f;
            return Mathf.Abs(a.x - b.x) < e && Mathf.Abs(a.y - b.y) < e
                && Mathf.Abs(a.width - b.width) < e && Mathf.Abs(a.height - b.height) < e;
        }

        // ------------------------------------------------------------------
        // Rain
        // ------------------------------------------------------------------

        private bool Raining
        {
            get
            {
                return rainFalls
                    && (phase == Phase.Idle || phase == Phase.Forming)
                    && CloudScience.RainfallRate(Type) > 0f;
            }
        }

        private void Rain()
        {
            if (!Raining)
            {
                return;
            }

            float amount = CloudScience.RainfallRate(Type) * Time.fixedDeltaTime;
            bool erosive = CloudScience.Erodes(Type);

            // A tall column under the cloud, so rain lands on whatever is
            // directly below it rather than on the whole level
            Bounds shape = ArtBounds;
            Vector2 size = new Vector2(shape.size.x * 0.85f, rainReach);
            Vector2 centre = new Vector2(shape.center.x, shape.min.y - rainReach * 0.5f);

            Collider2D[] hits = Physics2D.OverlapBoxAll(centre, size, 0f, rainMask);
            for (int i = 0; i < hits.Length; i++)
            {
                IRainTarget target = hits[i].GetComponent<IRainTarget>();
                if (target != null)
                {
                    target.ReceiveRain(Type, amount, erosive);
                }
            }
        }

        private void RainVisuals()
        {
            if (!Raining || phase != Phase.Idle)
            {
                return;
            }

            bool heavy = CloudScience.PrecipitationOf(Type) == Precipitation.Heavy;
            rainBudget += Time.deltaTime * (heavy ? 55f : 14f);

            Bounds shape = ArtBounds;
            while (rainBudget >= 1f)
            {
                rainBudget -= 1f;

                float x = shape.center.x + Random.Range(-0.42f, 0.42f) * shape.size.x;
                float y = shape.min.y + shape.size.y * Random.Range(0.15f, 0.3f);
                float floor = FloorBelow(x, shape.min.y);

                if (heavy)
                {
                    fxBack.Drop(new Vector2(x, y), new Vector2(-0.8f, -13f), 0.05f, 0.55f,
                                new Color(0.62f, 0.74f, 0.95f, 0.85f), floor, true);
                }
                else
                {
                    fxBack.Drop(new Vector2(x, y), new Vector2(-0.3f, -6.5f), 0.035f, 0.26f,
                                new Color(0.8f, 0.87f, 1f, 0.6f), floor, false);
                }
            }
        }

        private float FloorBelow(float x, float fromY)
        {
            RaycastHit2D hit = Physics2D.Raycast(new Vector2(x, fromY - 0.02f), Vector2.down, rainReach, rainLandsOn);
            return hit.collider != null ? hit.point.y : fromY - rainReach;
        }

        // ------------------------------------------------------------------
        // Animation
        // ------------------------------------------------------------------

        private void Animate(Pose pose, float now)
        {
            if (art.sprite != pose.Sprite)
            {
                art.sprite = pose.Sprite;
            }

            Repeat(art, pose.Repeats, pose.Drawn);

            float t = now + seed;
            const float tau = Mathf.PI * 2f;
            Vector2 envelope = Vector2.one;
            Vector2 offset = Vector2.zero;
            float alpha = 1f;

            // What the current change looks like
            switch (phase)
            {
                case Phase.Forming:
                {
                    float p = Mathf.Max(0f, (Elapsed(now) - mistDelay) / (FormDuration() - mistDelay));
                    if (Type == CloudType.Stratus)
                    {
                        // unrolls sideways from the middle of the spot
                        envelope.x = Mathf.Lerp(0.05f, 1f, CloudFx.OutCubic(p));
                        envelope.y = Mathf.LerpUnclamped(0.4f, 1f, CloudFx.OutBack(Mathf.Min(1f, p * 1.5f)));
                    }
                    else if (Type == CloudType.Cirrus)
                    {
                        // streaks out sideways, as if blown into place
                        envelope.x = Mathf.Lerp(0.3f, 1f, CloudFx.OutCubic(p));
                        envelope.y = Mathf.LerpUnclamped(0.5f, 1f, CloudFx.OutBack(p));
                        offset.x = Mathf.Lerp(-0.4f, 0f, CloudFx.OutCubic(p));
                    }
                    else
                    {
                        // condenses and pops into shape
                        float s = Mathf.LerpUnclamped(0.25f, 1f, CloudFx.OutBack(p));
                        envelope = new Vector2(s, s);
                    }

                    alpha = CloudFx.OutCubic(Mathf.Min(1f, p * 2.5f));
                    break;
                }

                case Phase.Morphing:
                {
                    float p = Elapsed(now) / morphSeconds;
                    float s = Mathf.Lerp(1f, 0.55f, CloudFx.OutCubic(p));
                    envelope = new Vector2(s, s);
                    alpha = Mathf.Lerp(1f, 0.35f, p);
                    break;
                }

                case Phase.Growing:
                {
                    // the cumulus dissolves into the tower that climbs out of it
                    float p = Mathf.Clamp01(Elapsed(now) / growSeconds);
                    alpha = Mathf.Lerp(0.35f, 1f, CloudFx.OutCubic(Mathf.Min(1f, p * 2.5f)));
                    if (fadingArt != null)
                    {
                        Color c = fadingArt.color;
                        c.a = 1f - CloudFx.OutCubic(Mathf.Min(1f, p * 2.5f));
                        fadingArt.color = c;
                        fadingArt.transform.localScale = Vector3.Scale(fadingArtScale, new Vector3(1f + 0.2f * p, 1f + 0.2f * p, 1f));
                    }

                    envelope.x = 1f + 0.03f * Mathf.Sin(t * tau * 3f) * (1f - p);
                    break;
                }

                case Phase.Shrinking:
                {
                    float p = Mathf.Clamp01(Elapsed(now) / ShrinkDuration());
                    envelope.x = 1f + 0.03f * Mathf.Sin(t * tau * 3f) * (1f - p);
                    break;
                }

                case Phase.Leaving:
                {
                    // spreads out, drifts up and thins away
                    float p = Mathf.Clamp01(Elapsed(now) / leaveSeconds);
                    float s = Mathf.Lerp(1f, 1.3f, CloudFx.OutCubic(p));
                    envelope = new Vector2(s, s * 0.9f);
                    offset.y += 0.3f * p;
                    alpha = 1f - CloudFx.OutCubic(p);
                    break;
                }
            }

            // How each type idles. Kept small, so the art never strays far
            // from the collider the player is standing on.
            switch (Type)
            {
                case CloudType.Cumulus:
                {
                    offset.y += Mathf.Sin(t * tau / 2.4f) * bobHeight;
                    float breathe = 1f + 0.015f * Mathf.Sin(t * tau / 1.9f);
                    envelope *= breathe;
                    break;
                }

                case CloudType.Stratus:
                    offset.y += Mathf.Sin(t * tau / 3.6f) * bobHeight * 0.35f;
                    envelope.x *= 1f + 0.008f * Mathf.Sin(t * tau / 2.8f);
                    break;

                case CloudType.Cirrus:
                    offset.x += Mathf.Sin(t * tau / 3.2f) * 0.07f;
                    alpha *= 0.85f + 0.15f * (0.5f + 0.5f * Mathf.Sin(t * tau / 1.7f));
                    break;

                case CloudType.Nimbus:
                {
                    offset.y += Mathf.Sin(t * tau / 3.2f) * bobHeight * 0.7f;
                    float swell = 1f + 0.02f * Mathf.Sin(t * tau / 2.6f);
                    envelope *= swell;
                    break;
                }

                case CloudType.Cumulonimbus:
                    envelope.x *= 1f + 0.012f * Mathf.Sin(t * tau / 2.2f + 1.3f);
                    envelope.y *= 1f + 0.012f * Mathf.Sin(t * tau / 2.2f);
                    break;
            }

            // Squash when the player lands, as a spring that settles
            float since = now - squashStart;
            float squash = squashStrength * Mathf.Exp(-since * 7f) * Mathf.Cos(since * 22f);
            envelope.y *= 1f - squash;
            envelope.x *= 1f + squash * 0.6f;
            offset.y -= squash * pose.Size.y * pose.Scale.y * 0.25f;

            // A cirrus flexes as it flings the player up
            float launch = (now - launchStart) / 0.35f;
            if (launch < 1f)
            {
                float k = launchPulse * (1f - CloudFx.OutCubic(launch));
                envelope.x *= 1f + k;
                envelope.y *= 1f - k * 0.8f;
            }

            // Shake for "not allowed"
            if (now < shakeUntil)
            {
                offset.x += Mathf.Sin(now * 70f) * 0.08f * ((shakeUntil - now) / 0.3f);
            }

            art.transform.localPosition = new Vector3(pose.Offset.x + offset.x, pose.Offset.y + offset.y, 0f);
            art.transform.localScale = new Vector3(pose.Size.x * pose.Scale.x / pose.Drawn.x * envelope.x,
                                                   pose.Size.y * pose.Scale.y / pose.Drawn.y * envelope.y, 1f);
            art.color = ArtColour(now, pose, alpha, launch < 1f);
        }

        /// <summary>Draws a picture whole, or with its middle repeated to fill <paramref name="size"/>.</summary>
        private static void Repeat(SpriteRenderer picture, bool repeats, Vector2 size)
        {
            SpriteDrawMode mode = repeats ? SpriteDrawMode.Tiled : SpriteDrawMode.Simple;
            if (picture.drawMode != mode)
            {
                picture.drawMode = mode;
            }

            if (repeats && picture.size != size)
            {
                picture.size = size;
            }
        }

        private Color ArtColour(float now, Pose pose, float alpha, bool launching)
        {
            bool placeholder = pose.Sprite == CloudFx.PlaceholderCloud;
            CloudType shown = phase == Phase.Growing || phase == Phase.Shrinking ? CloudType.Cumulonimbus : Type;
            Color colour = placeholder ? PlaceholderTint(shown) : Color.white;

            if (shown == CloudType.Cumulonimbus)
            {
                // Lightning flickers inside the storm cloud now and then
                if (phase == Phase.Idle && now >= nextFlicker)
                {
                    flickerUntil = now + 0.09f;
                    nextFlicker = now + Random.Range(1.2f, 3.2f);
                }

                Color resting = colour * new Color(0.86f, 0.87f, 0.93f, 1f);
                colour = now < flickerUntil ? Color.Lerp(colour, Color.white, 0.6f) : resting;
            }

            if (launching)
            {
                colour = Color.Lerp(colour, new Color(0.85f, 0.95f, 1f, colour.a), 0.5f);
            }

            colour.a *= alpha;
            return colour;
        }

        private Vector3 fadingArtScale = Vector3.one;

        private void ShowFadingArt()
        {
            if (fadingArt == null)
            {
                GameObject child = new GameObject("Fading Art");
                child.transform.SetParent(transform, false);
                fadingArt = child.AddComponent<SpriteRenderer>();
                fadingArt.sharedMaterial = art.sharedMaterial;
                fadingArt.sortingLayerID = art.sortingLayerID;
                fadingArt.sortingOrder = art.sortingOrder + 1;
            }

            fadingArt.sprite = art.sprite;
            Repeat(fadingArt, art.drawMode == SpriteDrawMode.Tiled, art.size);
            fadingArt.transform.localPosition = art.transform.localPosition;
            fadingArtScale = art.transform.localScale;
            fadingArt.transform.localScale = fadingArtScale;
            fadingArt.color = art.color;
            fadingArt.enabled = true;
        }

        private void HideFadingArt()
        {
            if (fadingArt != null)
            {
                fadingArt.enabled = false;
            }
        }

        /// <summary>Puffs boiling off the top of a cumulonimbus while it climbs.</summary>
        private void GrowthVisuals(float now)
        {
            if (phase != Phase.Growing)
            {
                return;
            }

            growPuffBudget += Time.deltaTime * 14f;
            Bounds shape = ArtBounds;
            Color colour = PuffColour(0.55f);
            while (growPuffBudget >= 1f)
            {
                growPuffBudget -= 1f;
                Vector2 at = new Vector2(shape.center.x + Random.Range(-0.4f, 0.4f) * shape.size.x,
                                         shape.max.y - Random.Range(0.1f, 0.5f));
                fxFront.CloudPuff(at, new Vector2(Random.Range(-0.5f, 0.5f), Random.Range(0.6f, 1.4f)),
                                  Random.Range(0.4f, 0.7f), 0.35f, 0.8f, colour);
            }
        }

        /// <summary>Little clouds flung out of the shape: forming, changing, evaporating.</summary>
        private void PuffBurst(int count, float speed)
        {
            Pose pose = RestPose(Type);
            Vector2 centre = (Vector2)transform.position + pose.Offset;
            Vector2 size = new Vector2(pose.Size.x * pose.Scale.x, pose.Size.y * pose.Scale.y);
            float puffSize = Mathf.Clamp(size.y * 0.45f, 0.3f, 0.9f);
            Color colour = PuffColour(0.7f);

            for (int i = 0; i < count; i++)
            {
                Vector2 at = centre + new Vector2(Random.Range(-0.45f, 0.45f) * size.x,
                                                  Random.Range(-0.35f, 0.35f) * size.y);
                Vector2 away = at - centre;
                Vector2 velocity = (away.sqrMagnitude > 0.0001f ? away.normalized : Vector2.up)
                                   * Random.Range(0.4f, 1.2f) * speed + Vector2.up * 0.2f;
                fxFront.CloudPuff(at, velocity, Random.Range(0.35f, 0.6f), puffSize, puffSize * 1.6f, colour);
            }
        }

        private Color PuffColour(float alpha)
        {
            // the sunlit colour of each type's art
            Color colour = Type == CloudType.Nimbus || Type == CloudType.Cumulonimbus ? new Color(0.65f, 0.69f, 0.76f)
                         : Type == CloudType.Stratus ? new Color(0.89f, 0.91f, 0.94f)
                         : Color.white;
            colour.a = alpha;
            return colour;
        }
    }
}
