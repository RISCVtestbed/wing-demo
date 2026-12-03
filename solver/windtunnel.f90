program windtunnel
!simulates an object in a windtunnel

    use vars
    use parallel

    implicit none

    call parallel_init()

    call get_params()

    call decompose()

    call setup()

    call solver()

    call output('output.dat')

    call parallel_finish()

end program
