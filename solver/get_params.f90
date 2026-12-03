subroutine get_params()
    use vars

    implicit none
    integer :: io


    open(unit=10,file='config.txt',IOSTAT=io,STATUS='old')
    if (io .eq. 0) then

        read(10,nml=gridparams,IOSTAT=io)
        if (io .eq. 0) then
            if (rank .eq. 0) print*, "Read in grid parameters"
        else
            if (rank .eq. 0) print*, "No grid parameters defined. Using defaults"
        endif

        rewind (unit=10)

        read(10,nml=shapeparams,IOSTAT=io)
        if (io .eq. 0) then
            if (rank .eq. 0) print*, "Read in shape parameters"
            !write(*,nml=shapeparams)
        else
            if (rank .eq. 0) print*, "WARNING: No shape parameters defined. Using defaults"
        endif

        rewind (unit=10)

        read(10,nml=mediumparams,IOSTAT=io)
        if (io .eq. 0) then
            if (rank .eq. 0) print*, "Read in medium parameters"
        else
            if (rank .eq. 0) print*, "WARNING: No medium parameters defined. Using defaults"
        endif

        rewind (unit=10)

        read(10,nml=vortparams,IOSTAT=io)
        if (io .eq. 0) then
            if (rank .eq. 0) print*, "Read in vorticity parameters"
        else
            if (rank .eq. 0) print*, "WARNING: No vorticity parameters defined. Using defaults"
        endif

    else
        if (rank .eq. 0) print*, "WARNING: No parameter file found. Using default parameters."
    endif
    close(10)

    dxx = (xrange(2)-xrange(1))/(real(nx)-1)
    dyy = (yrange(2)-yrange(1))/(real(ny)-1)

end subroutine
