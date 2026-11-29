using UnityEngine;
using UnityEngine.AI;

public class EnemyAI : MonoBehaviour
{
    public enum State { Patrol, Wait, Chase, Attack }
    public State currentState = State.Patrol;

    [Header("References")]
    public NavMeshAgent agent;
    public Transform player;

    private StarterAssets.FirstPersonController firstPersonController;
    public LayerMask whatIsPlayer;

    [Header("Stats")]
    public float health = 100f;

    [Header("Patrolling (waypoints)")]
    public Transform[] waypoints;
    public float arriveDistance = 0.5f;
    public float waitTimeAtWaypoint = 2f;

    [Header("Attacking")]
    public float timeBetweenAttacks = 1f;
    bool alreadyAttacked;
    public float attackDamage = 10f;
    public float damageDelay = 0.4f;
    public float attackAnimationLength = 1f;   // set this to your attack clip's length in seconds
    private bool attackSoundPlayed;
    private PlayerHealth playerHealth;

    [Header("Detection")]
    public float sightRange = 15f;
    public float attackRange = 2f;
    public bool playerInSightRange, playerInAttackRange;

    [Header("Animation")]
    public Animator anim;

    [Header("Audio")]
    public AudioClip walkingClip;
    public AudioClip idleClip;
    public AudioClip attackClip;
    public AudioClip hurtClip;
    public AudioClip deathClip;

    [Header("Idle Sound While Moving")]
    public float idleSoundMinInterval = 3f;
    public float idleSoundMaxInterval = 6f;
    private float idleSoundTimer;

    private AudioSource loopSource;
    private AudioSource oneShotSource;

    [Header("Death")]
    public float destroyDelay = 3f;

    bool isDead;
    int currentWaypoint;
    float waitTimer;

    private void Awake()
    {
        player = GameObject.Find("PlayerCapsule").transform;
        agent = GetComponent<NavMeshAgent>();
        if (anim == null) anim = GetComponentInChildren<Animator>();
        playerHealth = player.GetComponent<PlayerHealth>();
        firstPersonController = player.GetComponent<StarterAssets.FirstPersonController>();

        loopSource = gameObject.AddComponent<AudioSource>();
        loopSource.loop = true;
        loopSource.playOnAwake = false;
        loopSource.spatialBlend = 1f;
        loopSource.minDistance = 5f;

        oneShotSource = gameObject.AddComponent<AudioSource>();
        oneShotSource.playOnAwake = false;
        oneShotSource.spatialBlend = 1f;
        oneShotSource.minDistance = 5f;
    }

    private void Start()
    {
        idleSoundTimer = Random.Range(idleSoundMinInterval, idleSoundMaxInterval);
        ChangeState(State.Patrol);
    }

    private void Update()
    {
        if (isDead) return;

        bool playerHidden = firstPersonController != null && firstPersonController.IsHidden;

        if (playerHidden)
        {
            playerInSightRange = false;
            playerInAttackRange = false;
        }
        else
        {
            playerInSightRange = Physics.CheckSphere(transform.position, sightRange, whatIsPlayer);
            playerInAttackRange = Physics.CheckSphere(transform.position, attackRange, whatIsPlayer);
        }

        if (playerInSightRange && playerInAttackRange)
        {
            if (currentState != State.Attack) ChangeState(State.Attack);
        }
        else if (playerInSightRange)
        {
            if (currentState != State.Chase) ChangeState(State.Chase);
        }
        else if (currentState == State.Chase || currentState == State.Attack)
        {
            currentWaypoint = GetNearestWaypoint();
            ChangeState(State.Patrol);
        }

        switch (currentState)
        {
            case State.Patrol: UpdatePatrol(); break;
            case State.Wait: UpdateWait(); break;
            case State.Chase: UpdateChase(); break;
            case State.Attack: UpdateAttack(); break;
        }

        UpdateIdleSoundWhileMoving();
    }

    private void ChangeState(State newState)
    {
        currentState = newState;
        switch (newState)
        {
            case State.Patrol:
                GoToCurrentWaypoint();
                SetWalk(true);
                PlayLoop(walkingClip);
                break;

            case State.Wait:
                waitTimer = waitTimeAtWaypoint;
                agent.ResetPath();
                SetWalk(false);
                PlayLoop(idleClip);
                break;

            case State.Chase:
                SetWalk(true);
                PlayLoop(walkingClip);
                break;

            case State.Attack:
                agent.ResetPath();
                SetWalk(false);
                StopLoop();
                break;
        }
    }

    private void UpdateIdleSoundWhileMoving()
    {
        // Only while walking (patrol or chase)
        if (currentState != State.Patrol && currentState != State.Chase) return;

        idleSoundTimer -= Time.deltaTime;
        if (idleSoundTimer <= 0f)
        {
            PlaySfx(idleClip);
            idleSoundTimer = Random.Range(idleSoundMinInterval, idleSoundMaxInterval);
        }
    }

    private void PlayLoop(AudioClip clip)
    {
        if (loopSource == null) return;

        if (clip == null)
        {
            loopSource.Stop();
            return;
        }

        if (loopSource.clip == clip && loopSource.isPlaying) return;

        loopSource.clip = clip;
        loopSource.Play();
    }

    private void StopLoop()
    {
        if (loopSource != null) loopSource.Stop();
    }

    private void PlaySfx(AudioClip clip)
    {
        if (oneShotSource != null && clip != null)
            oneShotSource.PlayOneShot(clip);
    }

    private void SetWalk(bool value)
    {
        if (anim == null)
        {
            Debug.LogWarning("anim is NULL", this);
            return;
        }
        anim.SetBool("Walk", value);
    }

    private void UpdatePatrol()
    {
        if (waypoints == null || waypoints.Length == 0) return;

        if (!agent.pathPending && agent.remainingDistance <= arriveDistance)
        {
            if (waitTimeAtWaypoint > 0f)
            {
                ChangeState(State.Wait);
            }
            else
            {
                AdvanceWaypoint();
                GoToCurrentWaypoint();
            }
        }
    }

    private void UpdateWait()
    {
        waitTimer -= Time.deltaTime;
        if (waitTimer <= 0f)
        {
            AdvanceWaypoint();
            ChangeState(State.Patrol);
        }
    }

    private void GoToCurrentWaypoint()
    {
        if (waypoints == null || waypoints.Length == 0) return;
        agent.SetDestination(waypoints[currentWaypoint].position);
    }

    private void AdvanceWaypoint()
    {
        if (waypoints == null || waypoints.Length == 0) return;
        currentWaypoint = (currentWaypoint + 1) % waypoints.Length;
    }

    private int GetNearestWaypoint()
    {
        if (waypoints == null || waypoints.Length == 0) return 0;

        int nearest = 0;
        float best = float.MaxValue;
        for (int i = 0; i < waypoints.Length; i++)
        {
            float d = (waypoints[i].position - transform.position).sqrMagnitude;
            if (d < best) { best = d; nearest = i; }
        }
        return nearest;
    }

    private void UpdateChase()
    {
        agent.SetDestination(player.position);
    }

    private void UpdateAttack()
    {
        Vector3 dir = player.position - transform.position;
        dir.y = 0f;
        if (dir != Vector3.zero)
            transform.rotation = Quaternion.LookRotation(dir);

        if (!alreadyAttacked)
        {
            alreadyAttacked = true;
            if (anim != null) anim.SetTrigger("Attack");

            // Play the attack sound only once per attack animation
            if (!attackSoundPlayed)
            {
                attackSoundPlayed = true;
                PlaySfx(attackClip);
                Invoke(nameof(ResetAttackSound), attackAnimationLength);
            }

            Invoke(nameof(DealDamage), damageDelay);
            Invoke(nameof(ResetAttack), Mathf.Max(timeBetweenAttacks, attackAnimationLength));
        }
    }

    private void DealDamage()
    {
        if (isDead || playerHealth == null) return;
        if (!playerInAttackRange) return;

        playerHealth.TakeDamage(attackDamage);
    }

    private void ResetAttack()
    {
        alreadyAttacked = false;
    }

    private void ResetAttackSound()
    {
        attackSoundPlayed = false;
    }

    private void OnTriggerEnter(Collider other)
    {
        if (isDead) return;

        if (other.CompareTag("Weapon"))
        {
            CollisionDetection collisionDetection = other.GetComponentInParent<CollisionDetection>();
            if (collisionDetection != null)
            {
                health -= collisionDetection.damage;
                if (anim != null) anim.SetTrigger("Hit");
                Debug.Log("Enemy health is now: " + health);

                if (health <= 0)
                {
                    Die();
                }
                else
                {
                    PlaySfx(hurtClip);
                }
            }
        }
    }

    private void Die()
    {
        if (isDead) return;
        isDead = true;

        CancelInvoke();
        attackSoundPlayed = false;
        agent.isStopped = true;
        agent.enabled = false;

        StopLoop();
        PlaySfx(deathClip);

        if (anim != null)
        {
            anim.SetBool("Walk", false);
            anim.SetTrigger("Die");
        }

        foreach (Collider c in GetComponentsInChildren<Collider>())
            c.enabled = false;

        Destroy(gameObject, destroyDelay);
    }

    private void OnDrawGizmosSelected()
    {
        Gizmos.color = Color.yellow;
        Gizmos.DrawWireSphere(transform.position, sightRange);
        Gizmos.color = Color.red;
        Gizmos.DrawWireSphere(transform.position, attackRange);

        if (waypoints == null) return;
        Gizmos.color = Color.cyan;
        for (int i = 0; i < waypoints.Length; i++)
        {
            if (waypoints[i] == null) continue;
            Gizmos.DrawSphere(waypoints[i].position, 0.3f);
            Transform next = waypoints[(i + 1) % waypoints.Length];
            if (next != null) Gizmos.DrawLine(waypoints[i].position, next.position);
        }
    }
}