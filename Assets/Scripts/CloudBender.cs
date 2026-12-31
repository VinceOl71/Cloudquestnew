using System.Collections.Generic;
using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// Makes the warrior bend the clouds into place. When the learner forms,
    /// changes or removes a cloud, he strikes a pose, mist winds up around him
    /// and streams to the spot, and there it moves the way that cloud does.
    ///
    /// Only for show: the cloud itself, its timing and every rule stay with
    /// Cloud and CloudController. Bending decides where each blob of mist is.
    ///
    /// The prefab in Assets/Resources joins the player by itself when a level
    /// starts, so levels need no set-up. Delete that prefab and clouds simply
    /// pop into place as before.
    /// </summary>
    public class CloudBender : MonoBehaviour
    {
        /// <summary>The prefab's name inside a Resources folder.</summary>
        public const string PrefabName = "Cloud Bender";

        [Header("Poses")]
        [Tooltip("Standing: arm raised, then arm thrust forward.")]
        [SerializeField] private Sprite[] standing;

        [Tooltip("The warrior's own run frames, to find which step he is on.")]
        [SerializeField] private Sprite[] runLegs;

        [Tooltip("Arm raised, on each step of the run.")]
        [SerializeField] private Sprite[] runRaise;

        [Tooltip("Arm thrust forward, on each step of the run.")]
        [SerializeField] private Sprite[] runThrust;

        [Tooltip("Both arms up, used in the air.")]
        [SerializeField] private Sprite[] airborne;

        [Header("Where the mist leaves him, in the art as drawn (facing left)")]
        [SerializeField] private Vector2 raisedHand;
        [SerializeField] private Vector2 thrustHand;
        [SerializeField] private Vector2 airHand;

        [Header("Look")]
        [Tooltip("Wind that spins around him while he bends.")]
        [SerializeField] private Sprite[] swirl;

        [Tooltip("How strong the mist looks. 0 leaves only the poses.")]
        [Range(0f, 1f)]
        [SerializeField] private float strength = 1f;

        private const float FramesPerSecond = 12f;
        private const int MostAtOnce = 6;

        private static readonly Color Mist = new Color(1f, 1f, 1f);
        private static readonly Color Air = new Color(0.62f, 0.87f, 1f);
        private static readonly Color Rain = new Color(0.34f, 0.39f, 0.49f);
        private static readonly Color Water = new Color(0.25f, 0.55f, 0.95f);

        private class Bend
        {
            public BendingMove Move;
            public float Start;
            public Bounds Shape;
            public int CloudOrder;
        }

        private readonly List<Bend> bends = new List<Bend>();
        private readonly List<BendMark> marks = new List<BendMark>();
        private readonly List<SpriteRenderer> pool = new List<SpriteRenderer>();
        private int drawn;

        private PlayerMovement player;
        private SpriteRenderer body;
        private Collider2D bodyCollider;
        private SpriteRenderer swirlArt;

        // the pose on show, and the frame the Animator last chose for itself
        private Sprite posed;
        private Sprite animated;

        /// <summary>
        /// Puts a bender beside the player in this level. Returns null when
        /// there is no player or no prefab, and then nothing is bent.
        /// </summary>
        public static CloudBender JoinPlayer()
        {
            PlayerMovement warrior = Object.FindAnyObjectByType<PlayerMovement>();
            CloudBender prefab = Resources.Load<CloudBender>(PrefabName);
            if (warrior == null || prefab == null)
            {
                return null;
            }

            CloudBender bender = Instantiate(prefab);
            bender.name = PrefabName;
            bender.Follow(warrior);
            return bender;
        }

        /// <summary>Starts a move at a cloud whose finished shape is <paramref name="shape"/>.</summary>
        public void Perform(BendingMove move, Bounds shape, int cloudOrder)
        {
            if (player == null)
            {
                return;
            }

            if (bends.Count >= MostAtOnce)
            {
                bends.RemoveAt(0);
            }

            Bend bend = new Bend();
            bend.Move = move;
            bend.Start = Time.time;
            bend.Shape = shape;
            bend.CloudOrder = cloudOrder;
            bends.Add(bend);

            player.LookTowards(shape.center.x);
        }

        private void Follow(PlayerMovement warrior)
        {
            player = warrior;
            body = warrior.GetComponent<SpriteRenderer>();
            bodyCollider = warrior.GetComponent<Collider2D>();

            swirlArt = MakeRenderer("Swirl");
            swirlArt.sortingOrder = body.sortingOrder + 1;
        }

        // After the Animator has picked this frame's sprite, so the pose wins
        // for as long as it lasts and the Animator carries on by itself after
        private void LateUpdate()
        {
            if (player == null || body == null)
            {
                return;
            }

            for (int i = bends.Count - 1; i >= 0; i--)
            {
                if (Time.time - bends[i].Start >= Bending.Seconds(bends[i].Move))
                {
                    bends.RemoveAt(i);
                }
            }

            // the newest move decides the pose
            BendingPose pose = BendingPose.None;
            float since = 0f;
            if (bends.Count > 0)
            {
                Bend latest = bends[bends.Count - 1];
                since = Time.time - latest.Start;
                pose = Bending.PoseAt(latest.Move, since);
            }

            Vector2 hand = Strike(pose, since);
            Spin(pose, since);

            drawn = 0;
            for (int i = 0; i < bends.Count; i++)
            {
                Draw(bends[i], hand);
            }

            for (int i = drawn; i < pool.Count; i++)
            {
                pool[i].enabled = false;
            }
        }

        /// <summary>Shows the pose for how he is moving, and returns where his hand is.</summary>
        private Vector2 Strike(BendingPose pose, float since)
        {
            if (body.sprite != posed)
            {
                animated = body.sprite;
            }

            Vector2 hand = pose == BendingPose.Raise ? raisedHand : thrustHand;
            Sprite sprite = null;

            if (pose != BendingPose.None)
            {
                int arm = pose == BendingPose.Raise ? 0 : 1;
                if (!player.Grounded)
                {
                    sprite = Pick(airborne, (int)(since * FramesPerSecond));
                    hand = airHand;
                }
                else if (player.Walking)
                {
                    int step = Mathf.Max(0, System.Array.IndexOf(runLegs, animated));
                    sprite = Pick(arm == 0 ? runRaise : runThrust, step);
                }
                else
                {
                    sprite = Pick(standing, arm);
                }
            }

            if (sprite != null)
            {
                body.sprite = sprite;
            }
            else if (posed != null && body.sprite == posed && System.Array.IndexOf(airborne, posed) < 0)
            {
                // never leave him stuck in a pose the Animator does not know about
                body.sprite = animated;
            }

            posed = sprite;

            if (body.flipX)
            {
                hand.x = -hand.x;
            }

            return player.transform.TransformPoint(hand);
        }

        private void Spin(BendingPose pose, float since)
        {
            Sprite sprite = pose != BendingPose.None ? Pick(swirl, (int)(since * FramesPerSecond)) : null;
            swirlArt.enabled = sprite != null && strength > 0f;
            if (!swirlArt.enabled)
            {
                return;
            }

            swirlArt.sprite = sprite;
            swirlArt.flipX = body.flipX;
            swirlArt.transform.position = player.transform.position;
            swirlArt.transform.localScale = player.transform.lossyScale;
            swirlArt.color = new Color(1f, 1f, 1f, strength);
        }

        private void Draw(Bend bend, Vector2 hand)
        {
            Bounds stands = bodyCollider != null ? bodyCollider.bounds : body.bounds;
            BendFrame at = new BendFrame(hand.x, hand.y, stands.center.x, stands.min.y,
                                         bend.Shape.center.x, bend.Shape.center.y,
                                         bend.Shape.size.x, bend.Shape.size.y);

            marks.Clear();
            Bending.Marks(bend.Move, Time.time - bend.Start, at, marks);

            for (int i = 0; i < marks.Count; i++)
            {
                BendMark mark = marks[i];
                SpriteRenderer blob = NextBlob();

                int behind = mark.Part == BendPart.Cloud ? bend.CloudOrder - 1 : body.sortingOrder - 1;
                blob.sortingOrder = mark.Behind ? behind : body.sortingOrder + 1;

                blob.transform.position = new Vector3(mark.X, mark.Y, 0f);
                blob.transform.rotation = Quaternion.Euler(0f, 0f, mark.Angle);
                blob.transform.localScale = new Vector3(mark.Length, mark.Width, 1f);

                Color colour = ColourOf(mark.Tone);
                colour.a = mark.Alpha * strength;
                blob.color = colour;
            }
        }

        private static Color ColourOf(BendTone tone)
        {
            switch (tone)
            {
                case BendTone.Air:   return Air;
                case BendTone.Rain:  return Rain;
                case BendTone.Water: return Water;
                default:             return Mist;
            }
        }

        private SpriteRenderer NextBlob()
        {
            if (drawn == pool.Count)
            {
                SpriteRenderer made = MakeRenderer("Mist");
                made.sprite = CloudFx.SoftDot;
                pool.Add(made);
            }

            SpriteRenderer blob = pool[drawn];
            blob.enabled = true;
            drawn++;
            return blob;
        }

        /// <summary>A renderer that draws like the warrior: same material and sorting layer.</summary>
        private SpriteRenderer MakeRenderer(string label)
        {
            GameObject child = new GameObject(label);
            child.transform.SetParent(transform, false);
            SpriteRenderer made = child.AddComponent<SpriteRenderer>();
            made.sharedMaterial = body.sharedMaterial;
            made.sortingLayerID = body.sortingLayerID;
            made.enabled = false;
            return made;
        }

        private static Sprite Pick(Sprite[] frames, int index)
        {
            return frames != null && frames.Length > 0 ? frames[index % frames.Length] : null;
        }
    }
}
